import time
import threading
from datetime import datetime, timedelta
from enum import Enum
import json

class SignalState(Enum):
    """Traffic signal states"""
    RED = "red"
    YELLOW = "yellow"
    GREEN = "green"

class TrafficSignalController:
    """Advanced traffic signal controller with adaptive timing"""
    
    def __init__(self, intersection_id, database=None):
        self.intersection_id = intersection_id
        self.database = database
        
        # Signal timing constraints
        self.MIN_GREEN_TIME = 15  # Minimum green time (seconds)
        self.MAX_GREEN_TIME = 90  # Maximum green time (seconds)
        self.YELLOW_TIME = 3      # Yellow light duration
        self.ALL_RED_TIME = 2     # All-red clearance time
        
        # Current signal states
        self.current_ns_state = SignalState.RED
        self.current_ew_state = SignalState.GREEN
        
        # Timing variables
        self.current_ns_time = 0
        self.current_ew_time = 0
        self.cycle_start_time = datetime.now()
        
        # Traffic data
        self.current_traffic = {
            'north': 0, 'south': 0, 'east': 0, 'west': 0
        }
        
        # Control flags
        self.auto_mode = True
        self.emergency_override = False
        self.is_running = False
        
        # Performance tracking
        self.cycles_completed = 0
        self.total_vehicles_served = 0
        self.average_cycle_time = 60
        
        print(f"🚦 Signal controller initialized for {intersection_id}")
    
    def update_traffic_data(self, traffic_counts):
        """Update current traffic data"""
        self.current_traffic = traffic_counts.copy()
        
        # Log to database if available
        if self.database:
            self.database.log_traffic_data(self.intersection_id, traffic_counts)
    
    def calculate_adaptive_timing(self):
        """Calculate optimal signal timing based on current traffic"""
        total_vehicles = sum(self.current_traffic.values())
        
        if total_vehicles == 0:
            return {
                'north_south': self.MIN_GREEN_TIME,
                'east_west': self.MIN_GREEN_TIME
            }
        
        # Calculate traffic ratios
        ns_traffic = self.current_traffic['north'] + self.current_traffic['south']
        ew_traffic = self.current_traffic['east'] + self.current_traffic['west']
        
        ns_ratio = ns_traffic / total_vehicles if total_vehicles > 0 else 0.5
        ew_ratio = ew_traffic / total_vehicles if total_vehicles > 0 else 0.5
        
        # Base cycle time (can be adjusted based on traffic density)
        if total_vehicles > 40:  # Heavy traffic
            base_cycle = 120
        elif total_vehicles > 20:  # Moderate traffic
            base_cycle = 90
        else:  # Light traffic
            base_cycle = 60
        
        # Calculate green times
        ns_green = max(self.MIN_GREEN_TIME, 
                      min(self.MAX_GREEN_TIME, ns_ratio * base_cycle))
        ew_green = max(self.MIN_GREEN_TIME, 
                      min(self.MAX_GREEN_TIME, ew_ratio * base_cycle))
        
        return {
            'north_south': int(ns_green),
            'east_west': int(ew_green)
        }
    
    def calculate_time_of_day_adjustment(self):
        """Adjust timing based on time of day patterns"""
        current_hour = datetime.now().hour
        
        # Rush hour adjustments
        if 7 <= current_hour <= 9 or 17 <= current_hour <= 19:
            # During rush hours, increase overall cycle time
            return 1.2
        elif 22 <= current_hour or current_hour <= 6:
            # During night hours, decrease cycle time
            return 0.8
        else:
            # Normal hours
            return 1.0
    
    def get_queue_length_estimate(self, direction):
        """Estimate queue length based on vehicle count"""
        vehicle_count = self.current_traffic.get(direction, 0)
        
        # Rough estimation: each vehicle takes ~7 meters
        # Assume average of 4 vehicles can be served per green phase
        if vehicle_count <= 4:
            return 'short'
        elif vehicle_count <= 10:
            return 'medium'  
        else:
            return 'long'
    
    def detect_congestion_patterns(self):
        """Detect congestion patterns and suggest optimizations"""
        alerts = []
        
        # Check for heavily unbalanced traffic
        ns_total = self.current_traffic['north'] + self.current_traffic['south']
        ew_total = self.current_traffic['east'] + self.current_traffic['west']
        
        if ns_total > 0 and ew_total > 0:
            ratio = max(ns_total, ew_total) / min(ns_total, ew_total)
            
            if ratio > 3:  # One direction has 3x more traffic
                dominant_direction = "North-South" if ns_total > ew_total else "East-West"
                alerts.append({
                    'type': 'unbalanced_traffic',
                    'message': f'Heavy imbalance detected: {dominant_direction} has {ratio:.1f}x more traffic',
                    'severity': 'medium'
                })
        
        # Check for overall high congestion
        total_traffic = sum(self.current_traffic.values())
        if total_traffic > 50:
            alerts.append({
                'type': 'high_congestion',
                'message': f'High congestion detected: {total_traffic} vehicles waiting',
                'severity': 'high'
            })
        
        # Log alerts to database
        if self.database:
            for alert in alerts:
                self.database.log_alert(
                    self.intersection_id,
                    alert['type'],
                    alert['message'],
                    alert['severity']
                )
        
        return alerts
    
    def optimize_signal_timing(self):
        """Main optimization function"""
        if not self.auto_mode or self.emergency_override:
            return {
                'north_south': self.MIN_GREEN_TIME,
                'east_west': self.MIN_GREEN_TIME,
                'reason': 'Manual mode or emergency override active'
            }
        
        # Calculate base adaptive timing
        adaptive_timing = self.calculate_adaptive_timing()
        
        # Apply time-of-day adjustments
        time_adjustment = self.calculate_time_of_day_adjustment()
        
        optimized_timing = {
            'north_south': int(adaptive_timing['north_south'] * time_adjustment),
            'east_west': int(adaptive_timing['east_west'] * time_adjustment),
            'reason': f'Adaptive optimization (adjustment: {time_adjustment:.1f}x)'
        }
        
        # Ensure minimum times are respected
        optimized_timing['north_south'] = max(self.MIN_GREEN_TIME, 
                                            min(self.MAX_GREEN_TIME, optimized_timing['north_south']))
        optimized_timing['east_west'] = max(self.MIN_GREEN_TIME,
                                          min(self.MAX_GREEN_TIME, optimized_timing['east_west']))
        
        # Log to database
        if self.database:
            self.database.log_signal_timing(self.intersection_id, {
                'north_south': optimized_timing['north_south'],
                'east_west': optimized_timing['east_west']
            })
        
        return optimized_timing
    
    def emergency_mode(self, duration=300):
        """Activate emergency override (all red for specified duration)"""
        print(f"🚨 EMERGENCY MODE ACTIVATED for {duration} seconds")
        self.emergency_override = True
        self.current_ns_state = SignalState.RED
        self.current_ew_state = SignalState.RED
        
        if self.database:
            self.database.log_alert(
                self.intersection_id,
                'emergency_override',
                f'Emergency mode activated for {duration} seconds',
                'critical'
            )
        
        # Auto-deactivate after duration
        def deactivate_emergency():
            time.sleep(duration)
            self.emergency_override = False
            print("✅ Emergency mode deactivated")
        
        threading.Thread(target=deactivate_emergency, daemon=True).start()
    
    def manual_override(self, ns_time, ew_time):
        """Manually set signal timing"""
        self.auto_mode = False
        
        timing = {
            'north_south': max(self.MIN_GREEN_TIME, min(self.MAX_GREEN_TIME, ns_time)),
            'east_west': max(self.MIN_GREEN_TIME, min(self.MAX_GREEN_TIME, ew_time))
        }
        
        print(f"🖐️ Manual override: NS={timing['north_south']}s, EW={timing['east_west']}s")
        
        if self.database:
            self.database.log_alert(
                self.intersection_id,
                'manual_override',
                f'Manual timing set: NS={timing["north_south"]}s, EW={timing["east_west"]}s',
                'info'
            )
        
        return timing
    
    def restore_auto_mode(self):
        """Restore automatic signal optimization"""
        self.auto_mode = True
        print("🔄 Automatic signal control restored")
        
        if self.database:
            self.database.log_alert(
                self.intersection_id,
                'auto_restore',
                'Automatic signal control restored',
                'info'
            )
    
    def get_current_status(self):
        """Get current signal status and performance metrics"""
        timing = self.optimize_signal_timing()
        alerts = self.detect_congestion_patterns()
        
        # Calculate performance metrics
        cycle_time = timing['north_south'] + timing['east_west'] + \
                    (self.YELLOW_TIME * 2) + (self.ALL_RED_TIME * 2)
        
        # Estimate vehicles served per cycle
        max_vehicles_ns = min(timing['north_south'] // 3, 
                             self.current_traffic['north'] + self.current_traffic['south'])
        max_vehicles_ew = min(timing['east_west'] // 3,
                             self.current_traffic['east'] + self.current_traffic['west'])
        
        vehicles_per_cycle = max_vehicles_ns + max_vehicles_ew
        
        # Calculate efficiency score (0-100)
        total_waiting = sum(self.current_traffic.values())
        efficiency_score = min(100, (vehicles_per_cycle / max(1, total_waiting)) * 100)
        
        status = {
            'timestamp': datetime.now(),
            'intersection_id': self.intersection_id,
            'current_signals': {
                'north_south': self.current_ns_state.value,
                'east_west': self.current_ew_state.value
            },
            'optimized_timing': timing,
            'current_traffic': self.current_traffic,
            'performance': {
                'cycle_time': cycle_time,
                'estimated_vehicles_per_cycle': vehicles_per_cycle,
                'efficiency_score': efficiency_score,
                'cycles_completed': self.cycles_completed,
                'total_vehicles_served': self.total_vehicles_served
            },
            'control_status': {
                'auto_mode': self.auto_mode,
                'emergency_override': self.emergency_override,
                'is_running': self.is_running
            },
            'alerts': alerts,
            'queue_estimates': {
                'north': self.get_queue_length_estimate('north'),
                'south': self.get_queue_length_estimate('south'),
                'east': self.get_queue_length_estimate('east'),
                'west': self.get_queue_length_estimate('west')
            }
        }
        
        return status
    
    def simulate_cycle(self):
        """Simulate one complete signal cycle"""
        if self.emergency_override:
            print("🚨 Emergency mode active - all signals RED")
            return
        
        # Get optimized timing
        timing = self.optimize_signal_timing()
        
        print(f"\n🔄 Starting new cycle:")
        print(f"   NS Green: {timing['north_south']}s")
        print(f"   EW Green: {timing['east_west']}s")
        
        # North-South green phase
        self.current_ns_state = SignalState.GREEN
        self.current_ew_state = SignalState.RED
        print(f"🟢 North-South GREEN for {timing['north_south']} seconds")
        
        # Simulate vehicles being served
        ns_served = min(timing['north_south'] // 3, 
                       self.current_traffic['north'] + self.current_traffic['south'])
        self.current_traffic['north'] = max(0, self.current_traffic['north'] - ns_served//2)
        self.current_traffic['south'] = max(0, self.current_traffic['south'] - ns_served//2)
        
        # Yellow phase
        self.current_ns_state = SignalState.YELLOW
        print(f"🟡 North-South YELLOW for {self.YELLOW_TIME} seconds")
        
        # All red clearance
        self.current_ns_state = SignalState.RED
        print(f"🔴 All RED clearance for {self.ALL_RED_TIME} seconds")
        
        # East-West green phase
        self.current_ew_state = SignalState.GREEN
        self.current_ns_state = SignalState.RED
        print(f"🟢 East-West GREEN for {timing['east_west']} seconds")
        
        # Simulate vehicles being served
        ew_served = min(timing['east_west'] // 3,
                       self.current_traffic['east'] + self.current_traffic['west'])
        self.current_traffic['east'] = max(0, self.current_traffic['east'] - ew_served//2)
        self.current_traffic['west'] = max(0, self.current_traffic['west'] - ew_served//2)
        
        # Yellow phase
        self.current_ew_state = SignalState.YELLOW
        print(f"🟡 East-West YELLOW for {self.YELLOW_TIME} seconds")
        
        # All red clearance
        self.current_ew_state = SignalState.RED
        print(f"🔴 All RED clearance for {self.ALL_RED_TIME} seconds")
        
        # Update performance metrics
        self.cycles_completed += 1
        self.total_vehicles_served += (ns_served + ew_served)
        
        cycle_duration = timing['north_south'] + timing['east_west'] + \
                        (self.YELLOW_TIME * 2) + (self.ALL_RED_TIME * 2)
        
        self.average_cycle_time = ((self.average_cycle_time * (self.cycles_completed - 1)) + 
                                  cycle_duration) / self.cycles_completed
        
        print(f"✅ Cycle complete! Served {ns_served + ew_served} vehicles in {cycle_duration}s")

def main():
    """Test the signal controller"""
    print("🚦 SMART SIGNAL CONTROLLER TEST")
    print("-" * 40)
    
    # Create controller
    controller = TrafficSignalController("test_intersection")
    
    # Test scenarios
    print("\n📊 Testing different traffic scenarios...")
    
    # Scenario 1: Balanced traffic
    print("\n🎯 Scenario 1: Balanced Traffic")
    controller.update_traffic_data({'north': 10, 'south': 8, 'east': 9, 'west': 7})
    status1 = controller.get_current_status()
    print(f"   Optimized timing: NS={status1['optimized_timing']['north_south']}s, EW={status1['optimized_timing']['east_west']}s")
    print(f"   Efficiency score: {status1['performance']['efficiency_score']:.1f}%")
    
    # Scenario 2: Heavy North-South traffic
    print("\n🎯 Scenario 2: Heavy North-South Traffic")
    controller.update_traffic_data({'north': 25, 'south': 20, 'east': 5, 'west': 3})
    status2 = controller.get_current_status()
    print(f"   Optimized timing: NS={status2['optimized_timing']['north_south']}s, EW={status2['optimized_timing']['east_west']}s")
    print(f"   Efficiency score: {status2['performance']['efficiency_score']:.1f}%")
    print(f"   Alerts generated: {len(status2['alerts'])}")
    
    # Scenario 3: Light traffic (night time simulation)
    print("\n🎯 Scenario 3: Light Traffic (Night)")
    controller.update_traffic_data({'north': 2, 'south': 1, 'east': 3, 'west': 1})
    status3 = controller.get_current_status()
    print(f"   Optimized timing: NS={status3['optimized_timing']['north_south']}s, EW={status3['optimized_timing']['east_west']}s")
    print(f"   Efficiency score: {status3['performance']['efficiency_score']:.1f}%")
    
    # Test manual override
    print("\n🖐️ Testing Manual Override")
    manual_timing = controller.manual_override(45, 30)
    print(f"   Manual timing set: NS={manual_timing['north_south']}s, EW={manual_timing['east_west']}s")
    
    # Test emergency mode
    print("\n🚨 Testing Emergency Mode")
    controller.emergency_mode(60)  # 1 minute emergency
    
    # Restore auto mode
    print("\n🔄 Restoring Auto Mode")
    controller.restore_auto_mode()
    
    # Simulate a few cycles
    print("\n🔄 Simulating Traffic Cycles")
    controller.update_traffic_data({'north': 15, 'south': 12, 'east': 8, 'west': 10})
    
    for cycle in range(3):
        print(f"\n--- Cycle {cycle + 1} ---")
        controller.simulate_cycle()
        
        # Add some new traffic between cycles
        import random
        new_traffic = {
            'north': random.randint(5, 15),
            'south': random.randint(5, 15),
            'east': random.randint(3, 12),
            'west': random.randint(3, 12)
        }
        controller.update_traffic_data(new_traffic)
    
    # Final status
    final_status = controller.get_current_status()
    print("\n📈 FINAL PERFORMANCE SUMMARY")
    print("-" * 30)
    print(f"Cycles completed: {final_status['performance']['cycles_completed']}")
    print(f"Total vehicles served: {final_status['performance']['total_vehicles_served']}")
    print(f"Average cycle time: {controller.average_cycle_time:.1f}s")
    print(f"Current efficiency: {final_status['performance']['efficiency_score']:.1f}%")
    print("\n✅ Signal controller test completed!")

if __name__ == "__main__":
    main()
    