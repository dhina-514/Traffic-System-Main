import sqlite3
import pandas as pd
from datetime import datetime, timedelta
import json
import os

class TrafficDatabase:
    
    def __init__(self, db_path="data/traffic_data.db"):
        self.db_path = db_path
        self.ensure_directory_exists()
        self.init_database()
        print(f"✅ Database initialized at: {db_path}")
    
    def ensure_directory_exists(self):
        """Create directory if it doesn't exist"""
        directory = os.path.dirname(self.db_path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory)
    
    def init_database(self):
        """Initialize database with required tables"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Traffic logs table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS traffic_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME NOT NULL,
                    intersection_id TEXT NOT NULL,
                    north_count INTEGER DEFAULT 0,
                    south_count INTEGER DEFAULT 0,
                    east_count INTEGER DEFAULT 0,
                    west_count INTEGER DEFAULT 0,
                    total_vehicles INTEGER DEFAULT 0,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Signal timing logs
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS signal_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME NOT NULL,
                    intersection_id TEXT NOT NULL,
                    north_south_time INTEGER NOT NULL,
                    east_west_time INTEGER NOT NULL,
                    cycle_time INTEGER NOT NULL,
                    optimization_type TEXT DEFAULT 'auto',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Performance metrics table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS performance_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date DATE NOT NULL,
                    intersection_id TEXT NOT NULL,
                    avg_wait_time REAL,
                    total_vehicles INTEGER,
                    efficiency_score REAL,
                    congestion_events INTEGER DEFAULT 0,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # System alerts table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS system_alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME NOT NULL,
                    intersection_id TEXT NOT NULL,
                    alert_type TEXT NOT NULL,
                    message TEXT NOT NULL,
                    severity TEXT DEFAULT 'medium',
                    resolved BOOLEAN DEFAULT FALSE,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.commit()
    
    def log_traffic_data(self, intersection_id, traffic_counts, timestamp=None):
        """Store traffic count data"""
        if timestamp is None:
            timestamp = datetime.now()
        
        total = sum(traffic_counts.values())
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO traffic_logs 
                (timestamp, intersection_id, north_count, south_count, 
                 east_count, west_count, total_vehicles)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                timestamp,
                intersection_id,
                traffic_counts.get('north', 0),
                traffic_counts.get('south', 0),
                traffic_counts.get('east', 0),
                traffic_counts.get('west', 0),
                total
            ))
            
            conn.commit()
    
    def log_signal_timing(self, intersection_id, signal_timing, timestamp=None):
        """Store signal timing data"""
        if timestamp is None:
            timestamp = datetime.now()
        
        cycle_time = signal_timing['north_south'] + signal_timing['east_west']
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO signal_logs 
                (timestamp, intersection_id, north_south_time, east_west_time, cycle_time)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                timestamp,
                intersection_id,
                signal_timing['north_south'],
                signal_timing['east_west'],
                cycle_time
            ))
            
            conn.commit()
    
    def log_alert(self, intersection_id, alert_type, message, severity='medium'):
        """Log system alerts"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO system_alerts 
                (timestamp, intersection_id, alert_type, message, severity)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                datetime.now(),
                intersection_id,
                alert_type,
                message,
                severity
            ))
            
            conn.commit()
    
    def get_traffic_data(self, intersection_id, hours=24):
        """Retrieve traffic data for specified time period"""
        start_time = datetime.now() - timedelta(hours=hours)
        
        with sqlite3.connect(self.db_path) as conn:
            query = '''
                SELECT * FROM traffic_logs 
                WHERE intersection_id = ? AND timestamp >= ?
                ORDER BY timestamp DESC
            '''
            
            df = pd.read_sql_query(query, conn, params=(intersection_id, start_time))
            
            if not df.empty:
                df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            return df
    
    def get_hourly_averages(self, intersection_id, days=7):
        """Get hourly traffic averages over specified days"""
        start_time = datetime.now() - timedelta(days=days)
        
        with sqlite3.connect(self.db_path) as conn:
            query = '''
                SELECT 
                    CAST(strftime('%H', timestamp) AS INTEGER) as hour,
                    AVG(total_vehicles) as avg_vehicles,
                    COUNT(*) as data_points
                FROM traffic_logs 
                WHERE intersection_id = ? AND timestamp >= ?
                GROUP BY CAST(strftime('%H', timestamp) AS INTEGER)
                ORDER BY hour
            '''
            
            df = pd.read_sql_query(query, conn, params=(intersection_id, start_time))
            return df
    
    def get_performance_summary(self, intersection_id, days=30):
        """Get performance summary for specified period"""
        start_date = (datetime.now() - timedelta(days=days)).date()
        
        with sqlite3.connect(self.db_path) as conn:
            # Traffic volume summary
            traffic_query = '''
                SELECT 
                    DATE(timestamp) as date,
                    SUM(total_vehicles) as daily_vehicles,
                    AVG(total_vehicles) as avg_hourly_vehicles
                FROM traffic_logs 
                WHERE intersection_id = ? AND DATE(timestamp) >= ?
                GROUP BY DATE(timestamp)
                ORDER BY date DESC
            '''
            
            traffic_df = pd.read_sql_query(traffic_query, conn, params=(intersection_id, start_date))
            
            # Signal efficiency summary
            signal_query = '''
                SELECT 
                    DATE(timestamp) as date,
                    AVG(cycle_time) as avg_cycle_time,
                    COUNT(*) as signal_changes
                FROM signal_logs 
                WHERE intersection_id = ? AND DATE(timestamp) >= ?
                GROUP BY DATE(timestamp)
                ORDER BY date DESC
            '''
            
            signal_df = pd.read_sql_query(signal_query, conn, params=(intersection_id, start_date))
            
            return {
                'traffic_summary': traffic_df,
                'signal_summary': signal_df
            }
    
    def get_recent_alerts(self, intersection_id, hours=24):
        """Get recent system alerts"""
        start_time = datetime.now() - timedelta(hours=hours)
        
        with sqlite3.connect(self.db_path) as conn:
            query = '''
                SELECT * FROM system_alerts 
                WHERE intersection_id = ? AND timestamp >= ?
                ORDER BY timestamp DESC
            '''
            
            df = pd.read_sql_query(query, conn, params=(intersection_id, start_time))
            
            if not df.empty:
                df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            return df
    
    def calculate_efficiency_improvement(self, intersection_id, comparison_days=7):
        """Calculate efficiency improvement over time"""
        # Get recent data
        recent_start = datetime.now() - timedelta(days=comparison_days)
        older_start = recent_start - timedelta(days=comparison_days)
        
        with sqlite3.connect(self.db_path) as conn:
            # Recent period
            recent_query = '''
                SELECT AVG(cycle_time) as avg_cycle_time
                FROM signal_logs 
                WHERE intersection_id = ? AND timestamp >= ?
            '''
            
            recent_result = conn.execute(recent_query, (intersection_id, recent_start)).fetchone()
            
            # Older period
            older_query = '''
                SELECT AVG(cycle_time) as avg_cycle_time
                FROM signal_logs 
                WHERE intersection_id = ? AND timestamp >= ? AND timestamp < ?
            '''
            
            older_result = conn.execute(older_query, (intersection_id, older_start, recent_start)).fetchone()
            
            if recent_result[0] and older_result[0]:
                improvement = ((older_result[0] - recent_result[0]) / older_result[0]) * 100
                return max(0, improvement)  # Don't show negative improvements
            
            return 0
    
    def cleanup_old_data(self, days_to_keep=90):
        """Clean up old data to keep database size manageable"""
        cutoff_date = datetime.now() - timedelta(days=days_to_keep)
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Clean old traffic logs
            cursor.execute('DELETE FROM traffic_logs WHERE timestamp < ?', (cutoff_date,))
            deleted_traffic = cursor.rowcount
            
            # Clean old signal logs  
            cursor.execute('DELETE FROM signal_logs WHERE timestamp < ?', (cutoff_date,))
            deleted_signals = cursor.rowcount
            
            # Clean resolved alerts older than 30 days
            alert_cutoff = datetime.now() - timedelta(days=30)
            cursor.execute('DELETE FROM system_alerts WHERE timestamp < ? AND resolved = TRUE', (alert_cutoff,))
            deleted_alerts = cursor.rowcount
            
            conn.commit()
            
            return {
                'traffic_logs_deleted': deleted_traffic,
                'signal_logs_deleted': deleted_signals,
                'alerts_deleted': deleted_alerts
            }

# Test and demonstration functions
def create_sample_data():
    """Create sample data for testing"""
    db = TrafficDatabase()
    
    print("📊 Creating sample traffic data...")
    
    # Generate 7 days of hourly data
    for day in range(7):
        for hour in range(24):
            timestamp = datetime.now() - timedelta(days=day, hours=23-hour)
            
            # Simulate realistic traffic patterns
            base_traffic = [
                5, 3, 2, 2, 3, 8, 15, 25, 20, 15, 12, 14,
                16, 18, 20, 25, 30, 28, 22, 18, 12, 8, 6, 4
            ]
            
            # Add randomness
            import random
            north = max(0, base_traffic[hour] + random.randint(-5, 8))
            south = max(0, base_traffic[hour] + random.randint(-5, 8))
            east = max(0, int(base_traffic[hour] * 0.7) + random.randint(-3, 5))
            west = max(0, int(base_traffic[hour] * 0.7) + random.randint(-3, 5))
            
            traffic_counts = {
                'north': north,
                'south': south, 
                'east': east,
                'west': west
            }
            
            # Log traffic data
            db.log_traffic_data('intersection_001', traffic_counts, timestamp)
            
            # Calculate and log signal timing
            total = sum(traffic_counts.values())
            if total > 0:
                ns_ratio = (north + south) / total
                ew_ratio = (east + west) / total
                
                signal_timing = {
                    'north_south': max(15, min(60, int(ns_ratio * 90))),
                    'east_west': max(15, min(60, int(ew_ratio * 90)))
                }
                
                db.log_signal_timing('intersection_001', signal_timing, timestamp)
    
    print("✅ Sample data created successfully!")
    return db

def main():
    """Test the database system"""
    print("🗄️ TRAFFIC DATABASE SYSTEM TEST")
    print("-" * 40)
    
    # Create database and sample data
    db = create_sample_data()
    
    # Test data retrieval
    print("\n📈 Testing data retrieval...")
    
    # Get recent traffic data
    traffic_data = db.get_traffic_data('intersection_001', hours=24)
    print(f"Retrieved {len(traffic_data)} traffic records from last 24 hours")
    
    # Get hourly averages
    hourly_avg = db.get_hourly_averages('intersection_001', days=7)
    print(f"Calculated hourly averages: {len(hourly_avg)} hours")
    
    # Get performance summary
    performance = db.get_performance_summary('intersection_001', days=7)
    print(f"Performance summary: {len(performance['traffic_summary'])} days")
    
    # Calculate efficiency improvement
    improvement = db.calculate_efficiency_improvement('intersection_001')
    print(f"Efficiency improvement: {improvement:.1f}%")
    
    # Add some sample alerts
    db.log_alert('intersection_001', 'high_congestion', 'Heavy traffic detected on north-bound lane', 'high')
    db.log_alert('intersection_001', 'system_optimization', 'Signal timing optimized for current traffic', 'info')
    
    # Get recent alerts
    alerts = db.get_recent_alerts('intersection_001')
    print(f"Recent alerts: {len(alerts)}")
    
    print("\n✅ Database system test completed successfully!")
    print(f"📁 Database saved at: {db.db_path}")

if __name__ == "__main__":
    main()