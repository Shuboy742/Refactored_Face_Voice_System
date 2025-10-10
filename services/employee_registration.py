from __future__ import annotations

import json
from datetime import datetime
from typing import Dict, Optional
from pathlib import Path
import sqlite3

from services.sync_employees import EmployeeSyncManager


class EmployeeRegistrationManager:
    """Handles employee registration and updates"""
    
    def __init__(self):
        self.sync_manager = EmployeeSyncManager()
        self.db_path = Path("/home/stark/Desktop/Lost---Found-2.0/facial_recognition.db")
    
    def register_employee(self, employee_data: Dict) -> Dict:
        """Register a new employee with complete information"""
        try:
            # Validate required fields
            required_fields = ['employee_id', 'name', 'email', 'department', 'position']
            missing_fields = [field for field in required_fields if not employee_data.get(field)]
            
            if missing_fields:
                return {
                    'success': False,
                    'error': f'Missing required fields: {", ".join(missing_fields)}'
                }
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Check if employee already exists
            cursor.execute("SELECT COUNT(*) FROM employees WHERE employee_id = ?", 
                         (employee_data['employee_id'],))
            exists = cursor.fetchone()[0] > 0
            
            current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            if exists:
                # Update existing employee
                cursor.execute("""
                    UPDATE employees 
                    SET name = ?, email = ?, phone = ?, department = ?, position = ?,
                        dob = ?, jod = ?, special_notes = ?, updated_at = ?
                    WHERE employee_id = ?
                """, (
                    employee_data['name'],
                    employee_data.get('email'),
                    employee_data.get('phone'),
                    employee_data['department'],
                    employee_data['position'],
                    employee_data.get('dob'),
                    employee_data.get('jod'),
                    employee_data.get('special_notes', ''),
                    current_time,
                    employee_data['employee_id']
                ))
                action = 'updated'
            else:
                # Insert new employee
                cursor.execute("""
                    INSERT INTO employees 
                    (employee_id, name, email, phone, department, position, 
                     dob, jod, special_notes, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    employee_data['employee_id'],
                    employee_data['name'],
                    employee_data.get('email'),
                    employee_data.get('phone'),
                    employee_data['department'],
                    employee_data['position'],
                    employee_data.get('dob'),
                    employee_data.get('jod'),
                    employee_data.get('special_notes', ''),
                    current_time,
                    current_time
                ))
                action = 'created'
            
            conn.commit()
            conn.close()
            
            return {
                'success': True,
                'message': f'Employee {employee_data["employee_id"]} {action} successfully',
                'employee_id': employee_data['employee_id'],
                'action': action
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Database error: {str(e)}'
            }
    
    def get_employee(self, employee_id: str) -> Optional[Dict]:
        """Get employee information by ID"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT employee_id, name, email, phone, department, position,
                       dob, jod, special_notes, created_at, updated_at
                FROM employees WHERE employee_id = ?
            """, (employee_id,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return {
                    'employee_id': row[0],
                    'name': row[1],
                    'email': row[2],
                    'phone': row[3],
                    'department': row[4],
                    'position': row[5],
                    'dob': row[6],
                    'jod': row[7],
                    'special_notes': row[8],
                    'created_at': row[9],
                    'updated_at': row[10]
                }
            return None
            
        except Exception as e:
            print(f"Error getting employee {employee_id}: {e}")
            return None
    
    def list_all_employees(self) -> Dict:
        """Get all employees with sync status"""
        try:
            # Get database employees
            db_employees = self.sync_manager.get_database_employees()
            
            # Get face recognition status
            face_data = self.sync_manager.get_face_recognition_data()
            
            # Add face recognition info to each employee
            for emp_id, emp_data in db_employees.items():
                face_info = face_data.get(emp_id, {})
                emp_data['face_recognition'] = {
                    'enrolled': emp_id in face_data,
                    'times_recognized': face_info.get('times_recognized', 0),
                    'last_recognized': face_info.get('last_recognized'),
                    'confidence_threshold': face_info.get('confidence_threshold', 0.8)
                }
            
            return {
                'success': True,
                'employees': list(db_employees.values()),
                'total_count': len(db_employees),
                'face_recognition_count': len(face_data)
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Error listing employees: {str(e)}'
            }
    
    def sync_face_recognition_data(self) -> Dict:
        """Sync face recognition data to database"""
        try:
            results = self.sync_manager.sync_all_employees()
            return {
                'success': True,
                'message': 'Sync completed successfully',
                'results': results
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Sync failed: {str(e)}'
            }
    
    def get_registration_form_data(self) -> Dict:
        """Get data for registration form (departments, positions, etc.)"""
        return {
            'departments': [
                'Engineering',
                'HR',
                'Operations', 
                'Design',
                'Marketing',
                'Sales',
                'Finance',
                'General'
            ],
            'positions': [
                'Software Engineer',
                'Senior Software Engineer',
                'Team Lead',
                'Manager',
                'Director',
                'Designer',
                'UX Designer',
                'HR Manager',
                'Operations Lead',
                'Employee'
            ],
            'current_employees': len(self.sync_manager.get_database_employees()),
            'face_recognition_count': len(self.sync_manager.get_face_recognition_data())
        }
