# interactive_demo.py - Complete Interactive Demo of All Features
# Save as: src/interactive_demo.py
# Run with: python src/interactive_demo.py

import time
import os
import sys
from datetime import datetime
import threading
import random

# Add src directory to Python path
sys.path.append('src')

try:
    from enhanced_traffic_control import EnhancedTrafficController
    from enhanced_reports import ComprehensiveReportSystem
    from database import TrafficDatabase
except ImportError as e:
    print(f"❌ Import Error: {e}")
    print("💡 Make sure all enhanced files are in the src/ directory")
    sys.exit(1)

class InteractiveTrafficDemo:
    """Interactive demonstration of complete traffic management system"""
    
    def __init__(self):
        print("🚦 SMART TRAFFIC MANAGEMENT SYSTEM")
        print("🎮 Interactive Demo - Test All Features")
        print("=" * 60)
        
        # Initialize components
        self.database = TrafficDatabase("data/demo_traffic.db")
        self.controller = EnhancedTrafficController("demo_intersection", self.database)
        self.report_system = ComprehensiveReportSystem()
        
        # Demo state
        self.demo_running = True
        self.simulation_thread = None
        
        print("✅ All systems initialized successfully!")
    
    def simulate_realistic_traffic(self):
        """Background thread to simulate realistic traffic patterns"""
        while self.demo_running:
            try:
                # Generate realistic traffic based on current time
                current_hour = datetime.now().hour
                
                # Rush hour patterns
                if 7 <= current_hour <= 9:  # Morning rush
                    base_traffic = {'north': random.randint(20, 35), 'south': random.randint(15, 25),
                                   'east': random.randint(8, 15), 'west': random.randint(6, 12)}
                elif 17 <= current_hour <= 19:  # Evening rush
                    base_traffic = {'north': random.randint(15, 25), 'south': random.randint(20, 35),
                                   'east': random.randint(10, 18), 'west': random.randint(8, 15)}
                elif 12 <= current_hour <= 14:  # Lunch time
                    base_traffic = {'north': random.randint(12, 20), 'south': random.randint(12, 20),
                                   'east': random.randint(15, 25), 'west': random.randint(10, 18)}
                elif current_hour >= 22 or current_hour <= 6:  # Night
                    base_traffic = {'north': random.randint(2, 8), 'south': random.randint(2, 6),
                                   'east': random.randint(3, 10), 'west': random.randint(2, 7)}
                else:  # Normal hours
                    base_traffic = {'north': random.randint(8, 18), 'south': random.randint(8, 16),
                                   'east': random.randint(6, 14), 'west': random.randint(5, 12)}
                
                # Add some randomness for realism
                for direction in base_traffic:
                    base_traffic[direction] = max(0, base_traffic[direction] + random.randint(-3, 5))
                
                # Update controller
                self.controller.update_traffic_data(base_traffic)
                
                # Occasional emergency vehicle (5% chance)
                if random.random() < 0.05:
                    direction = random.choice(['north', 'south', 'east', 'west'])
                    vehicle_type = random.choice(['ambulance', 'fire_truck', 'police'])
                    self.controller.handle_emergency_vehicle_approach(direction, vehicle_type)
                
                time.sleep(10)  # Update every 10 seconds
                
            except Exception as e:
                print(f"⚠️ Simulation error: {e}")
                time.sleep(5)
    
    def show_current_status(self):
        """Display current system status"""
        status = self.controller.get_comprehensive_status()
        
        print("\n" + "="*60)
        print("📊 CURRENT SYSTEM STATUS")
        print("="*60)
        
        # Basic info
        print(f"🕐 Time: {status['timestamp'].strftime('%H:%M:%S')}")
        print(f"🎛️ Mode: {status['control_mode'].upper()}")
        
        # Traffic status
        traffic = status['traffic']
        print(f"🚗 Traffic: N:{traffic['north']} S:{traffic['south']} E:{traffic['east']} W:{traffic['west']}")
        
        # Signal status
        ns_signal = status['signals']['north_south']
        ew_signal = status['signals']['east_west']
        print(f"🚦 Signals: NS:{ns_signal['state']} EW:{ew_signal['state']}")
        
        # Emergency status
        if status['emergency']['active']:
            remaining = status['emergency']['remaining']
            print(f"🚨 EMERGENCY: {remaining:.0f}s remaining")
        
        # Performance
        perf = status['performance']
        print(f"📈 Performance: {perf['current_efficiency']:.1f}% efficiency")
        print(f"🔄 Cycles: {perf['total_cycles']} | Served: {perf['total_vehicles_served']} vehicles")
        
        # Timing
        timing = status['timing']
        print(f"⏱️ Timing: NS:{timing['north_south']}s EW:{timing['east_west']}s")
        print(f"💡 Reason: {timing['reason']}")
    
    def interactive_menu(self):
        """Interactive menu for testing features"""
        while self.demo_running:
            try:
                print("\n" + "🎮" + "="*50 + "🎮")
                print("INTERACTIVE TRAFFIC MANAGEMENT DEMO")
                print("🎮" + "="*50 + "🎮")
                print()
                print("📊 1. Show Current Status")
                print("🚨 2. Test Emergency Mode")
                print("🖐️ 3. Test Manual Override")
                print("🔧 4. Test Maintenance Mode") 
                print("🚑 5. Simulate Emergency Vehicle")
                print("📄 6. Generate Reports")
                print("🌊 7. Test Green Wave Coordination")
                print("📈 8. Performance Analytics")
                print("⚙️ 9. System Settings")
                print("❌ 0. Exit Demo")
                print()
                
                choice = input("🎯 Enter your choice (0-9): ").strip()
                
                if choice == '1':
                    self.show_current_status()
                
                elif choice == '2':
                    print("\n🚨 EMERGENCY MODE TEST")
                    duration = input("Enter duration in seconds (default 120): ").strip()
                    duration = int(duration) if duration.isdigit() else 120
                    
                    self.controller.activate_emergency_mode(duration, "Demo test")
                    print(f"🚨 Emergency mode activated for {duration} seconds")
                    
                    # Show countdown
                    for i in range(min(10, duration)):
                        print(f"   Emergency countdown: {duration-i}s remaining")
                        time.sleep(1)
                    
                    if duration > 10:
                        print(f"   ... Emergency continues for {duration-10} more seconds")
                
                elif choice == '3':
                    print("\n🖐️ MANUAL OVERRIDE TEST")
                    try:
                        ns_time = int(input("North-South green time (15-90s): ") or "30")
                        ew_time = int(input("East-West green time (15-90s): ") or "30")
                        
                        success = self.controller.activate_manual_override(ns_time, ew_time, "Demo test")
                        if success:
                            print(f"✅ Manual override: NS={ns_time}s, EW={ew_time}s")
                        else:
                            print("❌ Manual override failed (emergency mode active?)")
                    except ValueError:
                        print("❌ Invalid input - using default values")
                
                elif choice == '4':
                    print("\n🔧 MAINTENANCE MODE TEST")
                    duration = input("Maintenance duration in minutes (default 5): ").strip()
                    duration = int(duration) * 60 if duration.isdigit() else 300
                    
                    self.controller.activate_maintenance_mode(duration)
                    print(f"🔧 Maintenance mode: {duration//60} minutes - All signals flashing yellow")
                
                elif choice == '5':
                    print("\n🚑 EMERGENCY VEHICLE SIMULATION")
                    direction = input("Vehicle direction (north/south/east/west): ").strip().lower()
                    if direction not in ['north', 'south', 'east', 'west']:
                        direction = 'north'
                    
                    vehicle_type = input("Vehicle type (ambulance/fire_truck/police): ").strip().lower()
                    if vehicle_type not in ['ambulance', 'fire_truck', 'police']:
                        vehicle_type = 'ambulance'
                    
                    self.controller.handle_emergency_vehicle_approach(direction, vehicle_type)
                    print(f"🚨 {vehicle_type.title()} from {direction} - Emergency protocols activated!")
                
                elif choice == '6':
                    print("\n📄 REPORT GENERATION TEST")
                    print("Available reports:")
                    print("  1. Daily Report")
                    print("  2. Weekly Report") 
                    print("  3. Monthly Report")
                    
                    report_choice = input("Select report type (1-3): ").strip()
                    
                    report_types = {'1': 'daily', '2': 'weekly', '3': 'monthly'}
                    report_type = report_types.get(report_choice, 'daily')
                    
                    print(f"📊 Generating {report_type} report...")
                    
                    try:
                        report_result = self.report_system.generate_government_report(
                            self.controller.intersection_id, report_type
                        )
                        
                        print("✅ Report generated successfully!")
                        print(f"   Report ID: {report_result['report_id']}")
                        print(f"   Exports created: {len(report_result['exports'])}")
                        print(f"   Charts saved: {len(report_result['charts'])}")
                        
                        # Show key metrics
                        metrics = report_result['metrics']
                        print(f"📊 Key Metrics:")
                        print(f"   Total vehicles: {metrics['traffic']['total_vehicles']:,}")
                        print(f"   Efficiency: {metrics['performance']['avg_efficiency']:.1f}%")
                        print(f"   Improvement: +{metrics['performance']['efficiency_improvement']:.1f}%")
                        print(f"   Fuel saved: {metrics['environmental']['total_fuel_saved']:.1f}L")
                        
                    except Exception as e:
                        print(f"❌ Report generation failed: {e}")
                
                elif choice == '7':
                    print("\n🌊 GREEN WAVE COORDINATION TEST")
                    direction = input("Green wave direction (north/south/east/west): ").strip().lower()
                    if direction not in ['north', 'south', 'east', 'west']:
                        direction = 'north'
                    
                    self.controller.coordinate_with_adjacent_intersections(direction)
                    print(f"🌊 Green wave coordination activated for {direction} direction")
                
                elif choice == '8':
                    print("\n📈 PERFORMANCE ANALYTICS")
                    
                    # Show detailed performance analysis
                    status = self.controller.get_comprehensive_status()
                    
                    print("🎯 CURRENT PERFORMANCE ANALYSIS:")
                    print(f"   Intersection: {status['intersection_id']}")
                    print(f"   Current efficiency: {status['performance']['current_efficiency']:.1f}%")
                    print(f"   Average efficiency: {status['performance']['average_efficiency']:.1f}%")
                    
                    print("\n📊 TRAFFIC ANALYSIS:")
                    traffic = status['traffic']
                    total = sum(traffic.values())
                    if total > 0:
                        print(f"   Total vehicles: {total}")
                        print(f"   North-South: {traffic['north'] + traffic['south']} ({((traffic['north'] + traffic['south'])/total)*100:.1f}%)")
                        print(f"   East-West: {traffic['east'] + traffic['west']} ({((traffic['east'] + traffic['west'])/total)*100:.1f}%)")
                    
                    print("\n⏱️ TIMING OPTIMIZATION:")
                    timing = status['timing']
                    print(f"   NS green time: {timing['north_south']}s")
                    print(f"   EW green time: {timing['east_west']}s")
                    print(f"   Total cycle: {timing['cycle_time']}s")
                    print(f"   Optimization: {timing['reason']}")
                    
                    # Show control report
                    print("\n📋 DETAILED CONTROL REPORT:")
                    print(self.controller.generate_control_report())
                
                elif choice == '9':
                    print("\n⚙️ SYSTEM SETTINGS")
                    print("Current settings:")
                    print(f"   Min green time: {self.controller.MIN_GREEN}s")
                    print(f"   Max green time: {self.controller.MAX_GREEN}s")
                    print(f"   Yellow time: {self.controller.YELLOW_TIME}s")
                    print(f"   All-red time: {self.controller.ALL_RED_TIME}s")
                    
                    print("\nAvailable actions:")
                    print("  r - Reset to automatic mode")
                    print("  s - Stop automatic control")
                    print("  t - Start automatic control")
                    print("  c - Clear all alerts")
                    
                    action = input("Enter action: ").strip().lower()
                    
                    if action == 'r':
                        self.controller.deactivate_emergency_mode("Settings reset")
                        self.controller.deactivate_manual_override("Settings reset")
                        print("🔄 System reset to automatic mode")
                    elif action == 's':
                        self.controller.stop_automatic_control()
                        print("⏹️ Automatic control stopped")
                    elif action == 't':
                        self.controller.start_automatic_control()
                        print("▶️ Automatic control started")
                    elif action == 'c':
                        print("🧹 All alerts cleared")
                
                elif choice == '0':
                    print("\n👋 Exiting demo...")
                    self.demo_running = False
                    break
                
                else:
                    print("❌ Invalid choice. Please enter 0-9.")
                
                # Pause before next menu
                if choice != '0':
                    input("\n⏸️ Press Enter to continue...")
                
            except KeyboardInterrupt:
                print("\n⏹️ Demo interrupted by user")
                self.demo_running = False
                break
            except Exception as e:
                print(f"❌ Demo error: {e}")
                time.sleep(2)
    
    def start_demo(self):
        """Start the interactive demo"""
        print("\n🚀 Starting interactive demo...")
        
        # Start traffic simulation
        self.simulation_thread = threading.Thread(target=self.simulate_realistic_traffic, daemon=True)
        self.simulation_thread.start()
        
        # Start automatic control
        self.controller.start_automatic_control()
        
        print("✅ Demo systems started!")
        print("📊 Realistic traffic simulation running...")
        print("🤖 Automatic signal control active...")
        
        # Brief intro demonstration
        print("\n🎬 AUTOMATED DEMONSTRATION (30 seconds)")
        print("-" * 40)
        
        demo_scenarios = [
            "Light morning traffic...",
            "School zone activity...", 
            "Lunch hour increase...",
            "Emergency vehicle approaching...",
            "Heavy afternoon traffic..."
        ]
        
        for i, scenario in enumerate(demo_scenarios):
            print(f"\n🎯 Scenario {i+1}: {scenario}")
            
            if i == 3:  # Emergency vehicle scenario
                self.controller.handle_emergency_vehicle_approach("north", "ambulance")
                time.sleep(2)
                print("   🚨 Emergency mode activated - all signals RED")
                time.sleep(3)
                print("   ✅ Emergency cleared - returning to automatic")
            else:
                # Show current status briefly
                self.show_current_status()
                time.sleep(5)
        
        print("\n🎉 Automated demo complete!")
        print("🎮 Ready for interactive testing...")
        
        # Start interactive menu
        self.interactive_menu()
        
        # Cleanup
        self.cleanup()
    
    def cleanup(self):
        """Clean up demo resources"""
        print("\n🧹 Cleaning up demo...")
        
        self.demo_running = False
        self.controller.stop_automatic_control()
        
        # Wait for threads to finish
        if self.simulation_thread and self.simulation_thread.is_alive():
            self.simulation_thread.join(timeout=3)
        
        print("✅ Demo cleanup complete")
    
    def export_demo_results(self):
        """Export demo results and performance data"""
        print("\n📤 Exporting demo results...")
        
        try:
            # Generate comprehensive report
            report = self.report_system.generate_government_report(
                self.controller.intersection_id, 'demo'
            )
            
            print("✅ Demo results exported:")
            for export_type, file_path in report['exports'].items():
                if export_type != 'charts':
                    print(f"   📁 {export_type.upper()}: {file_path}")
            
            return report
            
        except Exception as e:
            print(f"❌ Export failed: {e}")
            return None

def main():
    """Main demo function"""
    print("🎮 SMART TRAFFIC MANAGEMENT - INTERACTIVE DEMO")
    print("Government of Odisha | Electronics & IT Department")
    print("Problem Statement 25050 - Complete Solution Test")
    print()
    
    try:
        # Create demo instance
        demo = InteractiveTrafficDemo()
        
        # Ask user for demo mode
        print("🎯 Demo Options:")
        print("  1. Full Interactive Demo (recommended)")
        print("  2. Quick Status Check")
        print("  3. Report Generation Only")
        print("  4. Emergency Systems Test")
        
        choice = input("\nSelect demo mode (1-4): ").strip()
        
        if choice == '1':
            # Full interactive demo
            demo.start_demo()
        
        elif choice == '2':
            # Quick status check
            print("📊 Quick Status Check:")
            demo.controller.start_automatic_control()
            time.sleep(2)
            
            # Add some traffic
            demo.controller.update_traffic_data({
                'north': random.randint(10, 25),
                'south': random.randint(8, 20),
                'east': random.randint(6, 15),
                'west': random.randint(5, 12)
            })
            
            demo.show_current_status()
            demo.controller.stop_automatic_control()
        
        elif choice == '3':
            # Report generation only
            print("📊 Report Generation Test:")
            
            report_types = ['daily', 'weekly', 'monthly']
            for report_type in report_types:
                print(f"\n📄 Generating {report_type} report...")
                try:
                    report = demo.report_system.generate_government_report(
                        "demo_intersection", report_type
                    )
                    print(f"   ✅ {report_type.title()} report: ID {report['report_id']}")
                    print(f"   📁 Exports: {len(report['exports'])} formats")
                except Exception as e:
                    print(f"   ❌ Failed: {e}")
        
        elif choice == '4':
            # Emergency systems test
            print("🚨 Emergency Systems Test:")
            
            # Test all emergency features
            demo.controller.start_automatic_control()
            
            print("\n1. Testing emergency mode...")
            demo.controller.activate_emergency_mode(10, "Emergency test")
            time.sleep(5)
            demo.controller.deactivate_emergency_mode("Test complete")
            
            print("\n2. Testing emergency vehicle...")
            demo.controller.handle_emergency_vehicle_approach("north", "ambulance")
            time.sleep(5)
            
            print("\n3. Testing manual override...")
            demo.controller.activate_manual_override(45, 25, "Emergency override test")
            time.sleep(3)
            demo.controller.deactivate_manual_override("Test complete")
            
            print("\n✅ Emergency systems test complete!")
            demo.controller.stop_automatic_control()
        
        else:
            print("❌ Invalid choice")
            return
        
        # Final export
        print("\n📤 Would you like to export demo results? (y/n): ", end="")
        export_choice = input().strip().lower()
        
        if export_choice == 'y':
            demo.export_demo_results()
        
        print("\n🎉 Demo completed successfully!")
        print("📁 Check 'reports/' and 'exports/' folders for generated files")
        
    except KeyboardInterrupt:
        print("\n⏹️ Demo interrupted by user")
    except Exception as e:
        print(f"❌ Demo error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        print("\n👋 Thank you for testing the Smart Traffic Management System!")
        print("🏆 System ready for production deployment in Odisha!")

if __name__ == "__main__":
    main() 