from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# File paths
METADATA_JSON_PATH = Path("/home/stark/Desktop/Lost---Found-2.0/enrolled_faces/metadata.json")
DB_PATH = Path("/home/stark/Desktop/Lost---Found-2.0/facial_recognition.db")


class EmployeeSyncManager:
    """Manages synchronization between face recognition metadata and database"""
    
    def __init__(self):
        self.metadata_path = METADATA_JSON_PATH
        self.db_path = DB_PATH
        
    def get_face_recognition_data(self) -> Dict[str, Dict]:
        """Load face recognition data from metadata.json"""
        if not self.metadata_path.exists():
            logger.warning(f"Metadata file not found: {self.metadata_path}")
            return {}
            
        try:
            with open(self.metadata_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                logger.info(f"Loaded {len(data)} face recognition records")
                return data
        except Exception as e:
            logger.error(f"Error loading metadata: {e}")
            return {}
    
    def get_database_employees(self) -> Dict[str, Dict]:
        """Get existing employees from database"""
        if not self.db_path.exists():
            logger.warning(f"Database not found: {self.db_path}")
            return {}
            
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get employees where employee_id matches face IDs
            cursor.execute("""
                SELECT employee_id, name, email, phone, department, position, 
                       dob, jod, special_notes, created_at, updated_at
                FROM employees 
                WHERE employee_id IN (SELECT DISTINCT employee_id FROM employees)
            """)
            
            employees = {}
            for row in cursor.fetchall():
                emp_id, name, email, phone, dept, pos, dob, jod, notes, created, updated = row
                employees[emp_id] = {
                    'employee_id': emp_id,
                    'name': name,
                    'email': email,
                    'phone': phone,
                    'department': dept,
                    'position': pos,
                    'dob': dob,
                    'jod': jod,
                    'special_notes': notes,
                    'created_at': created,
                    'updated_at': updated
                }
            
            conn.close()
            logger.info(f"Loaded {len(employees)} employees from database")
            return employees
            
        except Exception as e:
            logger.error(f"Error loading database employees: {e}")
            return {}
    
    def sync_employee_to_database(self, face_id: str, face_data: Dict) -> bool:
        """Sync a single employee from face recognition to database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Extract data from face recognition
            name = face_data.get('name', f'Employee {face_id}')
            current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            # Check if employee already exists
            cursor.execute("SELECT COUNT(*) FROM employees WHERE employee_id = ?", (face_id,))
            exists = cursor.fetchone()[0] > 0
            
            if exists:
                # Update existing employee
                cursor.execute("""
                    UPDATE employees 
                    SET name = ?, updated_at = ?
                    WHERE employee_id = ?
                """, (name, current_time, face_id))
                logger.info(f"Updated employee {face_id}: {name}")
            else:
                # Insert new employee with default values
                cursor.execute("""
                    INSERT INTO employees 
                    (employee_id, name, email, phone, department, position, dob, jod, 
                     special_notes, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    face_id,  # employee_id
                    name,     # name
                    f"{name.lower().replace(' ', '.')}@company.com",  # email
                    None,     # phone
                    "General", # department
                    "Employee", # position
                    None,     # dob
                    None,     # jod (joining date)
                    f"Face recognition enrolled on {face_data.get('enrolled_date', 'unknown')}",  # special_notes
                    current_time,  # created_at
                    current_time   # updated_at
                ))
                logger.info(f"Added new employee {face_id}: {name}")
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            logger.error(f"Error syncing employee {face_id}: {e}")
            return False
    
    def sync_all_employees(self) -> Dict[str, int]:
        """Sync all face recognition data to database"""
        face_data = self.get_face_recognition_data()
        if not face_data:
            logger.warning("No face recognition data found")
            return {"added": 0, "updated": 0, "errors": 0}
        
        results = {"added": 0, "updated": 0, "errors": 0}
        
        for face_id, data in face_data.items():
            try:
                # Check if this is an update or new addition
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM employees WHERE employee_id = ?", (face_id,))
                is_update = cursor.fetchone()[0] > 0
                conn.close()
                
                if self.sync_employee_to_database(face_id, data):
                    if is_update:
                        results["updated"] += 1
                    else:
                        results["added"] += 1
                else:
                    results["errors"] += 1
                    
            except Exception as e:
                logger.error(f"Error processing {face_id}: {e}")
                results["errors"] += 1
        
        logger.info(f"Sync completed: {results}")
        return results
    
    def get_sync_status(self) -> Dict:
        """Get current sync status between face recognition and database"""
        face_data = self.get_face_recognition_data()
        db_employees = self.get_database_employees()
        
        face_ids = set(face_data.keys())
        db_ids = set(db_employees.keys())
        
        return {
            "face_recognition_count": len(face_ids),
            "database_count": len(db_ids),
            "missing_in_db": list(face_ids - db_ids),
            "extra_in_db": list(db_ids - face_ids),
            "synced": list(face_ids & db_ids)
        }
    
    def update_employee_info(self, employee_id: str, updates: Dict) -> bool:
        """Update employee information in database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Build update query dynamically
            update_fields = []
            values = []
            
            for field, value in updates.items():
                if field in ['email', 'phone', 'department', 'position', 'dob', 'jod', 'special_notes']:
                    update_fields.append(f"{field} = ?")
                    values.append(value)
            
            if not update_fields:
                logger.warning(f"No valid fields to update for employee {employee_id}")
                return False
            
            # Add updated_at
            update_fields.append("updated_at = ?")
            values.append(datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
            
            # Add employee_id for WHERE clause
            values.append(employee_id)
            
            query = f"UPDATE employees SET {', '.join(update_fields)} WHERE employee_id = ?"
            cursor.execute(query, values)
            
            conn.commit()
            conn.close()
            
            logger.info(f"Updated employee {employee_id} with fields: {list(updates.keys())}")
            return True
            
        except Exception as e:
            logger.error(f"Error updating employee {employee_id}: {e}")
            return False


def sync_employees():
    """Main function to sync employees from face recognition to database"""
    sync_manager = EmployeeSyncManager()
    
    print("🔄 Starting employee synchronization...")
    print("="*50)
    
    # Show current status
    status = sync_manager.get_sync_status()
    print(f"📊 Current Status:")
    print(f"   Face Recognition Records: {status['face_recognition_count']}")
    print(f"   Database Records: {status['database_count']}")
    print(f"   Missing in Database: {status['missing_in_db']}")
    print(f"   Extra in Database: {status['extra_in_db']}")
    print()
    
    # Perform sync
    results = sync_manager.sync_all_employees()
    
    print(f"✅ Sync Results:")
    print(f"   Added: {results['added']}")
    print(f"   Updated: {results['updated']}")
    print(f"   Errors: {results['errors']}")
    
    return results


if __name__ == "__main__":
    sync_employees()
