# enhanced_traffic_control.py - Complete Traffic Control System
# Save as: src/enhanced_traffic_control.py

import time
import threading
from datetime import datetime, timedelta
from enum import Enum
import json
import sqlite3
import logging
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('data/logs/traffic_control.log'),
        logging.StreamHandler()
    ]
)

class SignalState(Enum):
    """Traffic signal states with colors"""
    RED = {"color": "red", "symbol": "🔴", "value": 0}
    YELLOW = {"color": "yellow", "symbol": "🟡", "value": 1}
    GREEN = {"color": "green", "symbol": "🟢", "value": 2}

class ControlMode(Enum):
    """System control modes"""
    AUTOMATIC = "automatic"
    MANUAL = "manual"
    EMERGENCY = "emergency"
    MAINTENANCE = "maintenance"

class EnhancedTrafficController:
    """Advanced traffic controller with full emergency and override capabilities"""
    
    def __init__(self, intersection_id, database=None):
        self.intersection_id = intersection_id
        self.database = database
        
        # Control state
        self.control_mode = ControlMode.AUTOMATIC
        self.emergency_active = False
        self.emergency_start_time = None
        self.emergency_duration = 0
        
        # Signal states
        self.ns_signal = SignalState.RED
        self.ew_signal = SignalState.GREEN
        self.ns_remaining_time = 0
        self.ew_remaining_time = 30
        
        # Timing constraints
        self.MIN_GREEN = 15
        self.MAX_GREEN = 90
        self.YELLOW_TIME = 3
        self.ALL_RED_TIME = 2
        
        # Manual override settings
        self.manual_ns_time = 30
        self.manual_ew_time = 30
        
        # Current traffic data
        self.current_traffic = {'north': 0, 'south': 0, 'east': 0, 'west': 0}
        
        # Performance tracking
        self.total_vehicles_served = 0
        self.total_cycles_completed = 0
        self.efficiency_history = []
        
        # Control locks and threading
        self.control_lock = threading.Lock()
        self.is_running = False
        self.control_thread = None
        
        # Initialize logging
        self.log_control_event("SYSTEM_INIT", f"Controller initialized for {intersection_id}")
        
        print(f"🚦 Enhanced Traffic Controller initialized for {intersection_id}")
    
    def log_control_event(self, event_type, message, severity="INFO"):
        """Log control events for audit trail"""
        log_entry = {
            'timestamp': datetime.now(),
            'intersection_id': self.intersection_id,
            'event_type': event_type,
            'message': message,
            'control_mode': self.control_mode.value,
            'emergency_active': self.emergency_active,
            'severity': severity
        }
        
        # Log to file
        if severity == "ERROR":
            logging.error(f"{event_type}: {message}")
        elif severity == "WARNING":
            logging.warning(f"{event_type}: {message}")
        else:
            logging.info(f"{event_type}: {message}")
        
        # Save to database if available
        if self.database:
            try:
                self.database.log_alert(
                    self.intersection_id,
                    event_type.lower(),
                    message,
                    severity.lower()
                )
            except Exception as e:
                logging.error(f"Failed to log to database: {e}")
    
    def activate_emergency_mode(self, duration=300, reason="Manual activation"):
        """Activate emergency mode with all signals red"""
        with self.control_lock:
            self.emergency_active = True
            self.emergency_start_time = datetime.now()
            self.emergency_duration = duration
            self.control_mode = ControlMode.EMERGENCY
            
            # Set all signals to red immediately
            self.ns_signal = SignalState.RED
            self.ew_signal = SignalState.RED
            self.ns_remaining_time = 0
            self.ew_remaining_time = 0
            
            self.log_control_event(
                "EMERGENCY_ACTIVATED",
                f"Emergency mode activated for {duration}s. Reason: {reason}",
                "WARNING"
            )
            
            print(f"🚨 EMERGENCY MODE ACTIVATED for {duration} seconds")
            print(f"   Reason: {reason}")
            print(f"   All signals: RED")
            
            # Schedule automatic deactivation
            def auto_deactivate():
                time.sleep(duration)
                if self.emergency_active:  # Check if still active
                    self.deactivate_emergency_mode("Automatic timeout")
            
            threading.Thread(target=auto_deactivate, daemon=True).start()
            
            return True
    
    def deactivate_emergency_mode(self, reason="Manual deactivation"):
        """Deactivate emergency mode and return to previous state"""
        with self.control_lock:
            if not self.emergency_active:
                return False
            
            self.emergency_active = False
            self.emergency_start_time = None
            self.emergency_duration = 0
            self.control_mode = ControlMode.AUTOMATIC  # Return to auto mode
            
            self.log_control_event(
                "EMERGENCY_DEACTIVATED",
                f"Emergency mode deactivated. Reason: {reason}",
                "INFO"
            )
            
            print(f"✅ Emergency mode deactivated")
            print(f"   Reason: {reason}")
            print(f"   Returning to automatic control")
            
            return True
    
    def activate_manual_override(self, ns_time, ew_time, reason="Operator decision"):
        """Activate manual signal timing override"""
        if self.emergency_active:
            self.log_control_event(
                "MANUAL_OVERRIDE_BLOCKED",
                "Manual override blocked - emergency mode active",
                "WARNING"
            )
            return False
        
        with self.control_lock:
            # Validate timing constraints
            ns_time = max(self.MIN_GREEN, min(self.MAX_GREEN, ns_time))
            ew_time = max(self.MIN_GREEN, min(self.MAX_GREEN, ew_time))
            
            self.control_mode = ControlMode.MANUAL
            self.manual_ns_time = ns_time
            self.manual_ew_time = ew_time
            
            self.log_control_event(
                "MANUAL_OVERRIDE_ACTIVATED",
                f"Manual override: NS={ns_time}s, EW={ew_time}s. Reason: {reason}",
                "WARNING"
            )
            
            print(f"🖐️ MANUAL OVERRIDE ACTIVATED")
            print(f"   North-South: {ns_time} seconds")
            print(f"   East-West: {ew_time} seconds")
            print(f"   Reason: {reason}")
            
            return True
    
    def deactivate_manual_override(self, reason="Return to auto"):
        """Return to automatic mode from manual override"""
        with self.control_lock:
            if self.control_mode != ControlMode.MANUAL:
                return False
            
            self.control_mode = ControlMode.AUTOMATIC
            
            self.log_control_event(
                "MANUAL_OVERRIDE_DEACTIVATED", 
                f"Returned to automatic mode. Reason: {reason}",
                "INFO"
            )
            
            print(f"🔄 Automatic mode restored")
            print(f"   Reason: {reason}")
            
            return True
    
    def activate_maintenance_mode(self, duration=1800):  # 30 minutes default
        """Activate maintenance mode with flashing yellow"""
        with self.control_lock:
            self.control_mode = ControlMode.MAINTENANCE
            self.ns_signal = SignalState.YELLOW
            self.ew_signal = SignalState.YELLOW
            
            self.log_control_event(
                "MAINTENANCE_ACTIVATED",
                f"Maintenance mode activated for {duration}s - All signals flashing yellow",
                "WARNING"
            )
            
            print(f"🔧 MAINTENANCE MODE ACTIVATED for {duration//60} minutes")
            print(f"   All signals: FLASHING YELLOW")
            
            # Auto-deactivate after duration
            def auto_deactivate_maintenance():
                time.sleep(duration)
                if self.control_mode == ControlMode.MAINTENANCE:
                    self.deactivate_maintenance_mode("Automatic timeout")
            
            threading.Thread(target=auto_deactivate_maintenance, daemon=True).start()
            
            return True
    
    def deactivate_maintenance_mode(self, reason="Maintenance complete"):
        """Deactivate maintenance mode"""
        with self.control_lock:
            if self.control_mode != ControlMode.MAINTENANCE:
                return False
            
            self.control_mode = ControlMode.AUTOMATIC
            
            self.log_control_event(
                "MAINTENANCE_DEACTIVATED",
                f"Maintenance mode deactivated. Reason: {reason}",
                "INFO"
            )
            
            print(f"✅ Maintenance mode deactivated")
            print(f"   Returning to automatic control")
            
            return True
    
    def update_traffic_data(self, traffic_data):
        """Update current traffic data with validation"""
        # Validate input data
        required_directions = ['north', 'south', 'east', 'west']
        for direction in required_directions:
            if direction not in traffic_data:
                traffic_data[direction] = 0
            else:
                traffic_data[direction] = max(0, int(traffic_data[direction]))
        
        self.current_traffic = traffic_data.copy()
        
        # Log significant traffic changes
        total_traffic = sum(traffic_data.values())
        if total_traffic > 50:
            self.log_control_event(
                "HIGH_TRAFFIC_DETECTED",
                f"High traffic volume detected: {total_traffic} vehicles",
                "WARNING"
            )
        
        # Update database
        if self.database:
            self.database.log_traffic_data(self.intersection_id, traffic_data)
    
    def calculate_optimal_timing(self):
        """Calculate optimal signal timing based on current conditions"""
        if self.emergency_active:
            return {
                'north_south': 0,
                'east_west': 0,
                'cycle_time': 0,
                'efficiency': 0,
                'reason': 'Emergency mode - All signals RED'
            }
        
        if self.control_mode == ControlMode.MANUAL:
            return {
                'north_south': self.manual_ns_time,
                'east_west': self.manual_ew_time,
                'cycle_time': self.manual_ns_time + self.manual_ew_time + 10,
                'efficiency': self.estimate_manual_efficiency(),
                'reason': 'Manual override active'
            }
        
        if self.control_mode == ControlMode.MAINTENANCE:
            return {
                'north_south': 0,
                'east_west': 0,
                'cycle_time': 0,
                'efficiency': 0,
                'reason': 'Maintenance mode - Flashing yellow'
            }
        
        # Automatic optimization
        total_vehicles = sum(self.current_traffic.values())
        
        if total_vehicles == 0:
            return {
                'north_south': self.MIN_GREEN,
                'east_west': self.MIN_GREEN,
                'cycle_time': self.MIN_GREEN * 2 + 10,
                'efficiency': 100,
                'reason': 'No traffic detected - minimum timing'
            }
        
        # Calculate traffic distribution
        ns_traffic = self.current_traffic['north'] + self.current_traffic['south']
        ew_traffic = self.current_traffic['east'] + self.current_traffic['west']
        
        # Apply time-of-day factors
        current_hour = datetime.now().hour
        time_factor = self.get_time_of_day_factor(current_hour)
        
        # Calculate base cycle time
        if total_vehicles > 40:
            base_cycle = 100 * time_factor
        elif total_vehicles > 20:
            base_cycle = 80 * time_factor
        else:
            base_cycle = 60 * time_factor
        
        # Calculate proportional timing
        if total_vehicles > 0:
            ns_ratio = ns_traffic / total_vehicles
            ew_ratio = ew_traffic / total_vehicles
        else:
            ns_ratio = ew_ratio = 0.5
        
        ns_time = max(self.MIN_GREEN, min(self.MAX_GREEN, int(ns_ratio * base_cycle)))
        ew_time = max(self.MIN_GREEN, min(self.MAX_GREEN, int(ew_ratio * base_cycle)))
        
        # Calculate efficiency
        max_served = min(total_vehicles, (ns_time//3) + (ew_time//3))
        efficiency = (max_served / total_vehicles) * 100 if total_vehicles > 0 else 100
        
        cycle_time = ns_time + ew_time + (self.YELLOW_TIME * 2) + (self.ALL_RED_TIME * 2)
        
        return {
            'north_south': ns_time,
            'east_west': ew_time,
            'cycle_time': cycle_time,
            'efficiency': min(95, efficiency),
            'reason': f'AI-optimized (time factor: {time_factor:.1f}x)'
        }
    
    def get_time_of_day_factor(self, hour):
        """Get time-of-day adjustment factor"""
        if 7 <= hour <= 9 or 17 <= hour <= 19:  # Rush hours
            return 1.2
        elif 22 <= hour or hour <= 6:  # Night hours
            return 0.8
        elif 12 <= hour <= 14:  # Lunch hours
            return 1.1
        else:
            return 1.0
    
    def estimate_manual_efficiency(self):
        """Estimate efficiency of current manual settings"""
        total_vehicles = sum(self.current_traffic.values())
        if total_vehicles == 0:
            return 100
        
        # Simple efficiency calculation for manual mode
        estimated_served = min(total_vehicles, 
                             (self.manual_ns_time//3) + (self.manual_ew_time//3))
        return (estimated_served / total_vehicles) * 100
    
    def execute_signal_cycle(self):
        """Execute one complete signal cycle"""
        if self.emergency_active:
            # Emergency mode - all red
            self.ns_signal = SignalState.RED
            self.ew_signal = SignalState.RED
            return
        
        if self.control_mode == ControlMode.MAINTENANCE:
            # Maintenance mode - flashing yellow
            self.ns_signal = SignalState.YELLOW
            self.ew_signal = SignalState.YELLOW
            return
        
        # Get optimal timing
        timing = self.calculate_optimal_timing()
        
        print(f"\n🔄 Starting signal cycle:")
        print(f"   NS Green: {timing['north_south']}s")
        print(f"   EW Green: {timing['east_west']}s")
        print(f"   Efficiency: {timing['efficiency']:.1f}%")
        
        # Phase 1: North-South Green
        self.ns_signal = SignalState.GREEN
        self.ew_signal = SignalState.RED
        self.ns_remaining_time = timing['north_south']
        self.ew_remaining_time = 0
        
        print(f"🟢 North-South GREEN for {timing['north_south']}s")
        
        # Simulate serving vehicles
        ns_served = min(timing['north_south'] // 3, 
                       self.current_traffic['north'] + self.current_traffic['south'])
        self.current_traffic['north'] = max(0, self.current_traffic['north'] - ns_served//2)
        self.current_traffic['south'] = max(0, self.current_traffic['south'] - ns_served//2)
        
        # Phase 2: North-South Yellow
        time.sleep(0.1)  # Brief pause for simulation
        self.ns_signal = SignalState.YELLOW
        print(f"🟡 North-South YELLOW for {self.YELLOW_TIME}s")
        
        # Phase 3: All Red clearance
        time.sleep(0.1)
        self.ns_signal = SignalState.RED
        self.ew_signal = SignalState.RED
        print(f"🔴 All RED clearance for {self.ALL_RED_TIME}s")
        
        # Phase 4: East-West Green
        time.sleep(0.1)
        self.ns_signal = SignalState.RED
        self.ew_signal = SignalState.GREEN
        self.ns_remaining_time = 0
        self.ew_remaining_time = timing['east_west']
        
        print(f"🟢 East-West GREEN for {timing['east_west']}s")
        
        # Simulate serving vehicles
        ew_served = min(timing['east_west'] // 3,
                       self.current_traffic['east'] + self.current_traffic['west'])
        self.current_traffic['east'] = max(0, self.current_traffic['east'] - ew_served//2)
        self.current_traffic['west'] = max(0, self.current_traffic['west'] - ew_served//2)
        
        # Phase 5: East-West Yellow
        time.sleep(0.1)
        self.ew_signal = SignalState.YELLOW
        print(f"🟡 East-West YELLOW for {self.YELLOW_TIME}s")
        
        # Phase 6: All Red clearance
        time.sleep(0.1)
        self.ns_signal = SignalState.RED
        self.ew_signal = SignalState.RED
        print(f"🔴 All RED clearance for {self.ALL_RED_TIME}s")
        
        # Update performance metrics
        total_served = ns_served + ew_served
        self.total_vehicles_served += total_served
        self.total_cycles_completed += 1
        
        self.efficiency_history.append(timing['efficiency'])
        if len(self.efficiency_history) > 100:  # Keep last 100 cycles
            self.efficiency_history.pop(0)
        
        # Log cycle completion
        self.log_control_event(
            "CYCLE_COMPLETED",
            f"Cycle {self.total_cycles_completed}: Served {total_served} vehicles, Efficiency {timing['efficiency']:.1f}%"
        )
        
        # Log to database
        if self.database:
            self.database.log_signal_timing(self.intersection_id, {
                'north_south': timing['north_south'],
                'east_west': timing['east_west']
            })
        
        print(f"✅ Cycle complete: Served {total_served} vehicles")
    
    def start_automatic_control(self):
        """Start automatic signal control in background thread"""
        if self.is_running:
            print("⚠️ Control already running")
            return False
        
        self.is_running = True
        
        def control_loop():
            """Main control loop"""
            while self.is_running:
                try:
                    if not self.emergency_active and self.control_mode != ControlMode.MAINTENANCE:
                        self.execute_signal_cycle()
                    
                    # Wait for next cycle (simulate timing)
                    time.sleep(5)  # Shortened for demo - in real system would be full cycle time
                    
                except Exception as e:
                    self.log_control_event(
                        "CONTROL_ERROR",
                        f"Error in control loop: {str(e)}",
                        "ERROR"
                    )
                    time.sleep(10)  # Wait before retrying
        
        self.control_thread = threading.Thread(target=control_loop, daemon=True)
        self.control_thread.start()
        
        self.log_control_event("AUTO_CONTROL_STARTED", "Automatic signal control started")
        print("🚀 Automatic signal control started")
        return True
    
    def stop_automatic_control(self):
        """Stop automatic signal control"""
        self.is_running = False
        if self.control_thread and self.control_thread.is_alive():
            self.control_thread.join(timeout=5)
        
        self.log_control_event("AUTO_CONTROL_STOPPED", "Automatic signal control stopped")
        print("⏹️ Automatic signal control stopped")
    
    def get_emergency_status(self):
        """Get current emergency mode status"""
        if not self.emergency_active:
            return {'active': False}
        
        elapsed = (datetime.now() - self.emergency_start_time).total_seconds()
        remaining = max(0, self.emergency_duration - elapsed)
        
        return {
            'active': True,
            'start_time': self.emergency_start_time,
            'duration': self.emergency_duration,
            'elapsed': elapsed,
            'remaining': remaining,
            'auto_deactivate_in': remaining
        }
    
    def get_comprehensive_status(self):
        """Get complete system status"""
        emergency_status = self.get_emergency_status()
        timing = self.calculate_optimal_timing()
        
        status = {
            'timestamp': datetime.now(),
            'intersection_id': self.intersection_id,
            'control_mode': self.control_mode.value,
            'signals': {
                'north_south': {
                    'state': self.ns_signal.value['symbol'],
                    'color': self.ns_signal.value['color'],
                    'remaining_time': self.ns_remaining_time
                },
                'east_west': {
                    'state': self.ew_signal.value['symbol'],
                    'color': self.ew_signal.value['color'],
                    'remaining_time': self.ew_remaining_time
                }
            },
            'traffic': self.current_traffic.copy(),
            'timing': timing,
            'performance': {
                'total_cycles': self.total_cycles_completed,
                'total_vehicles_served': self.total_vehicles_served,
                'average_efficiency': sum(self.efficiency_history) / len(self.efficiency_history) if self.efficiency_history else 0,
                'current_efficiency': timing['efficiency']
            },
            'emergency': emergency_status,
            'manual_settings': {
                'ns_time': self.manual_ns_time,
                'ew_time': self.manual_ew_time
            } if self.control_mode == ControlMode.MANUAL else None
        }
        
        return status
    
    def handle_emergency_vehicle_approach(self, direction, vehicle_type="ambulance"):
        """Handle approaching emergency vehicle"""
        print(f"🚨 Emergency vehicle ({vehicle_type}) approaching from {direction}")
        
        # Activate emergency mode
        self.activate_emergency_mode(
            duration=180,  # 3 minutes
            reason=f"{vehicle_type.title()} approaching from {direction}"
        )
        
        # Log high-priority event
        self.log_control_event(
            "EMERGENCY_VEHICLE",
            f"{vehicle_type.title()} detected approaching from {direction} - Emergency mode activated",
            "WARNING"
        )
        
        return True
    
    def coordinate_with_adjacent_intersections(self, green_wave_direction):
        """Coordinate with adjacent intersections for green wave"""
        # This would integrate with other intersection controllers
        self.log_control_event(
            "GREEN_WAVE_COORDINATION",
            f"Coordinating green wave for {green_wave_direction} direction",
            "INFO"
        )
        
        print(f"🌊 Green wave coordination activated for {green_wave_direction}")
        
        # Adjust timing for coordination
        if green_wave_direction in ['north', 'south']:
            # Prioritize north-south timing
            self.manual_ns_time = min(self.MAX_GREEN, self.manual_ns_time + 15)
        else:
            # Prioritize east-west timing
            self.manual_ew_time = min(self.MAX_GREEN, self.manual_ew_time + 15)
        
        return True
    
    def generate_control_report(self):
        """Generate control system performance report"""
        if len(self.efficiency_history) == 0:
            return "No performance data available"
        
        avg_efficiency = sum(self.efficiency_history) / len(self.efficiency_history)
        
        report = f"""
🚦 CONTROL SYSTEM PERFORMANCE REPORT
Intersection: {self.intersection_id}
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

📊 OPERATIONAL METRICS:
- Total Cycles Completed: {self.total_cycles_completed}
- Total Vehicles Served: {self.total_vehicles_served:,}
- Average Efficiency: {avg_efficiency:.1f}%
- Current Traffic: {sum(self.current_traffic.values())} vehicles

🎛️ CONTROL STATUS:
- Mode: {self.control_mode.value.upper()}
- Emergency Active: {'YES' if self.emergency_active else 'NO'}
- Auto Control Running: {'YES' if self.is_running else 'NO'}

🎯 PERFORMANCE vs TARGETS:
- Efficiency Target (75%): {'✅ ACHIEVED' if avg_efficiency >= 75 else '❌ BELOW TARGET'} ({avg_efficiency:.1f}%)
- Service Target: {'✅ ACHIEVED' if self.total_vehicles_served > 1000 else '⚠️ PENDING'}

📈 RECENT EFFICIENCY TREND:
- Last 10 cycles: {[round(x, 1) for x in self.efficiency_history[-10:]]}
- Trend: {'↗️ IMPROVING' if len(self.efficiency_history) >= 2 and self.efficiency_history[-1] > self.efficiency_history[-2] else '↘️ DECLINING' if len(self.efficiency_history) >= 2 else '➡️ STABLE'}
"""
        return report

def test_enhanced_controller():
    """Test the enhanced traffic controller"""
    print("🚦 ENHANCED TRAFFIC CONTROLLER TEST")
    print("=" * 50)
    
    # Initialize controller
    controller = EnhancedTrafficController("test_intersection")
    
    # Start automatic control
    controller.start_automatic_control()
    
    # Test normal operation
    print("\n🎯 Testing normal traffic scenarios...")
    
    # Scenario 1: Light traffic
    controller.update_traffic_data({'north': 5, 'south': 4, 'east': 3, 'west': 2})
    time.sleep(2)
    
    # Scenario 2: Heavy north-south traffic
    print("\n🚗 Heavy north-south traffic scenario...")
    controller.update_traffic_data({'north': 25, 'south': 20, 'east': 5, 'west': 3})
    time.sleep(2)
    
    # Test emergency mode
    print("\n🚨 Testing emergency vehicle approach...")
    controller.handle_emergency_vehicle_approach("north", "ambulance")
    time.sleep(3)
    
    # Test manual override
    print("\n🖐️ Testing manual override...")
    controller.activate_manual_override(45, 30, "Traffic operator decision")
    time.sleep(2)
    
    # Test maintenance mode
    print("\n🔧 Testing maintenance mode...")
    controller.activate_maintenance_mode(300)  # 5 minutes
    time.sleep(2)
    
    # Return to automatic
    print("\n🔄 Returning to automatic mode...")
    controller.deactivate_maintenance_mode("Testing complete")
    controller.deactivate_manual_override("Testing complete")
    
    # Test green wave coordination
    print("\n🌊 Testing green wave coordination...")
    controller.coordinate_with_adjacent_intersections("north")
    time.sleep(2)
    
    # Get final status
    final_status = controller.get_comprehensive_status()
    print("\n📊 FINAL STATUS:")
    print(f"   Control Mode: {final_status['control_mode']}")
    print(f"   Total Cycles: {final_status['performance']['total_cycles']}")
    print(f"   Vehicles Served: {final_status['performance']['total_vehicles_served']}")
    print(f"   Average Efficiency: {final_status['performance']['average_efficiency']:.1f}%")
    
    # Generate control report
    print("\n📋 CONTROL PERFORMANCE REPORT:")
    print(controller.generate_control_report())
    
    # Stop controller
    controller.stop_automatic_control()
    print("\n✅ Enhanced traffic controller test completed!")

if __name__ == "__main__":
    test_enhanced_controller()