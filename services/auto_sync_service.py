"""
Automatic Synchronization Service
Monitors enrolled_faces/metadata.json and automatically syncs to facial_recognition.db
Ensures voice assistant always has the latest employee data
"""
import json
import sqlite3
import threading
import time
from pathlib import Path
from datetime import datetime
import logging
from typing import Dict, Optional
import hashlib

logger = logging.getLogger(__name__)

# Paths
METADATA_JSON_PATH = Path("enrolled_faces/metadata.json")
DATABASE_PATH = Path("facial_recognition.db")

# Sync interval (in seconds)
SYNC_INTERVAL = 10  # Check every 10 seconds


class AutoSyncService:
    """
    Automatically syncs enrolled_faces/metadata.json to facial_recognition.db
    """
    
    def __init__(
        self,
        metadata_path: Path = METADATA_JSON_PATH,
        db_path: Path = DATABASE_PATH,
        sync_interval: int = SYNC_INTERVAL
    ):
        """
        Initialize the auto-sync service.
        
        Args:
            metadata_path: Path to metadata.json
            db_path: Path to facial_recognition.db
            sync_interval: Seconds between sync checks
        """
        self.metadata_path = metadata_path
        self.db_path = db_path
        self.sync_interval = sync_interval
        
        self.running = False
        self.sync_thread = None
        self.last_hash = None
        
        # Ensure database exists
        self._ensure_database()
    
    def _ensure_database(self):
        """Ensure database and employees table exist"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Create employees table if not exists
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS employees (
                    employee_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    email TEXT,
                    phone TEXT,
                    department TEXT,
                    position TEXT,
                    dob TEXT,
                    jod TEXT,
                    special_notes TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            conn.commit()
            conn.close()
            logger.info("✅ Database and employees table verified")
        except Exception as e:
            logger.error(f"Failed to ensure database: {e}")
    
    def _get_file_hash(self) -> Optional[str]:
        """Get hash of metadata.json to detect changes"""
        try:
            if not self.metadata_path.exists():
                return None
            
            with open(self.metadata_path, 'rb') as f:
                return hashlib.md5(f.read()).hexdigest()
        except Exception as e:
            logger.error(f"Failed to get file hash: {e}")
            return None
    
    def _load_metadata(self) -> Dict:
        """Load metadata.json"""
        try:
            if not self.metadata_path.exists():
                logger.warning(f"Metadata file not found: {self.metadata_path}")
                return {}
            
            with open(self.metadata_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load metadata: {e}")
            return {}
    
    def _get_existing_employee_ids(self) -> set:
        """Get existing employee IDs from database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT employee_id FROM employees")
            ids = {row[0] for row in cursor.fetchall()}
            conn.close()
            return ids
        except Exception as e:
            logger.error(f"Failed to get existing employee IDs: {e}")
            return set()
    
    def _sync_employee_to_db(self, employee_id: str, metadata: Dict) -> bool:
        """
        Sync a single employee from metadata to database.
        
        Args:
            employee_id: Employee ID (e.g., "001")
            metadata: Metadata dict for this employee
        
        Returns:
            True if successful
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Extract data from metadata
            name = metadata.get('name', f'Employee {employee_id}')
            
            # Get additional fields if they exist
            email = metadata.get('email', None)
            phone = metadata.get('phone', metadata.get('phone_number', None))
            department = metadata.get('department', None)
            position = metadata.get('position', None)
            dob = metadata.get('dob', metadata.get('date_of_birth', None))
            jod = metadata.get('jod', metadata.get('joining_date', None))
            special_notes = metadata.get('special_notes', None)
            
            # Check if employee already exists
            cursor.execute("SELECT employee_id FROM employees WHERE employee_id = ?", (employee_id,))
            exists = cursor.fetchone() is not None
            
            if exists:
                # Update existing employee
                cursor.execute("""
                    UPDATE employees
                    SET name = ?,
                        email = ?,
                        phone = ?,
                        department = ?,
                        position = ?,
                        dob = ?,
                        jod = ?,
                        special_notes = ?,
                        updated_at = ?
                    WHERE employee_id = ?
                """, (
                    name, email, phone, department, position,
                    dob, jod, special_notes,
                    datetime.now().isoformat(),
                    employee_id
                ))
                logger.info(f"✅ Updated employee {employee_id} ({name}) in database")
            else:
                # Insert new employee
                cursor.execute("""
                    INSERT INTO employees (
                        employee_id, name, email, phone, department, position,
                        dob, jod, special_notes, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    employee_id, name, email, phone, department, position,
                    dob, jod, special_notes,
                    datetime.now().isoformat(),
                    datetime.now().isoformat()
                ))
                logger.info(f"🆕 Added new employee {employee_id} ({name}) to database")
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            logger.error(f"Failed to sync employee {employee_id}: {e}")
            return False
    
    def sync_now(self) -> Dict:
        """
        Perform immediate sync from metadata.json to database.
        
        Returns:
            Dictionary with sync results
        """
        logger.info("🔄 Starting sync from metadata.json to database...")
        
        # Load metadata
        metadata = self._load_metadata()
        if not metadata:
            return {
                'success': False,
                'message': 'No metadata found',
                'synced': 0,
                'failed': 0
            }
        
        # Get existing employees in DB
        existing_ids = self._get_existing_employee_ids()
        
        # Sync each employee
        synced_count = 0
        failed_count = 0
        new_employees = []
        updated_employees = []
        
        for employee_id, employee_data in metadata.items():
            is_new = employee_id not in existing_ids
            
            if self._sync_employee_to_db(employee_id, employee_data):
                synced_count += 1
                if is_new:
                    new_employees.append(employee_id)
                else:
                    updated_employees.append(employee_id)
            else:
                failed_count += 1
        
        # Update last hash
        self.last_hash = self._get_file_hash()
        
        result = {
            'success': True,
            'synced': synced_count,
            'failed': failed_count,
            'new_employees': new_employees,
            'updated_employees': updated_employees,
            'timestamp': datetime.now().isoformat()
        }
        
        logger.info(f"✅ Sync complete: {synced_count} synced, {failed_count} failed")
        if new_employees:
            logger.info(f"   🆕 New employees: {', '.join(new_employees)}")
        if updated_employees:
            logger.info(f"   🔄 Updated employees: {', '.join(updated_employees)}")
        
        return result
    
    def _sync_loop(self):
        """Background sync loop"""
        logger.info(f"🔄 Auto-sync service started (checking every {self.sync_interval}s)")
        
        # Initial sync
        try:
            self.sync_now()
        except Exception as e:
            logger.error(f"Initial sync failed: {e}")
        
        while self.running:
            try:
                time.sleep(self.sync_interval)
                
                # Check if file has changed
                current_hash = self._get_file_hash()
                
                if current_hash and current_hash != self.last_hash:
                    logger.info("📝 Changes detected in metadata.json")
                    self.sync_now()
                
            except Exception as e:
                logger.error(f"Sync loop error: {e}")
    
    def start(self):
        """Start the auto-sync service in background"""
        if self.running:
            logger.warning("Auto-sync service already running")
            return
        
        self.running = True
        self.sync_thread = threading.Thread(target=self._sync_loop, daemon=True)
        self.sync_thread.start()
        logger.info("✅ Auto-sync service started")
    
    def stop(self):
        """Stop the auto-sync service"""
        if not self.running:
            return
        
        self.running = False
        if self.sync_thread:
            self.sync_thread.join(timeout=5)
        logger.info("🛑 Auto-sync service stopped")
    
    def get_status(self) -> Dict:
        """Get current sync service status"""
        return {
            'running': self.running,
            'metadata_path': str(self.metadata_path),
            'metadata_exists': self.metadata_path.exists(),
            'database_path': str(self.db_path),
            'database_exists': self.db_path.exists(),
            'sync_interval': self.sync_interval,
            'last_hash': self.last_hash
        }


# Global auto-sync service instance
_global_sync_service = None
_sync_service_lock = threading.Lock()


def get_sync_service(
    auto_start: bool = True
) -> AutoSyncService:
    """
    Get or create the global auto-sync service instance.
    
    Args:
        auto_start: Whether to automatically start the service
    
    Returns:
        AutoSyncService instance
    """
    global _global_sync_service
    
    with _sync_service_lock:
        if _global_sync_service is None:
            _global_sync_service = AutoSyncService()
            if auto_start:
                _global_sync_service.start()
        return _global_sync_service


if __name__ == "__main__":
    # Test the auto-sync service
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    logger.info("=" * 70)
    logger.info("AUTO-SYNC SERVICE TEST")
    logger.info("=" * 70)
    
    # Create service
    service = AutoSyncService()
    
    # Test immediate sync
    logger.info("\n📝 Testing immediate sync...")
    result = service.sync_now()
    
    logger.info(f"\nSync Result:")
    logger.info(f"  Success: {result['success']}")
    logger.info(f"  Synced: {result['synced']}")
    logger.info(f"  Failed: {result['failed']}")
    logger.info(f"  New employees: {result.get('new_employees', [])}")
    logger.info(f"  Updated employees: {result.get('updated_employees', [])}")
    
    # Test status
    logger.info("\n📊 Service Status:")
    status = service.get_status()
    for key, value in status.items():
        logger.info(f"  {key}: {value}")
    
    # Test background sync
    logger.info("\n🔄 Testing background sync...")
    logger.info("Starting service (will run for 30 seconds)...")
    service.start()
    
    try:
        time.sleep(30)
    except KeyboardInterrupt:
        logger.info("\nInterrupted by user")
    
    service.stop()
    
    logger.info("\n" + "=" * 70)
    logger.info("Test completed!")
    logger.info("=" * 70)

