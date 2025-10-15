"""
Fairness Tracker for Voice Assistant
Prevents bias by tracking greeting frequency and ensuring equal opportunity for all employees
"""

import json
import time
import logging
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from collections import defaultdict

logger = logging.getLogger(__name__)


class EmployeeFairnessTracker:
    """
    Tracks greeting frequency and implements fairness scoring to prevent employee bias
    """
    
    def __init__(self, data_file: str = "data/fairness_tracking.json", max_confidence_difference: float = 0.2):
        """
        Initialize fairness tracker
        
        Args:
            data_file: Path to fairness tracking data file
            max_confidence_difference: Maximum allowed difference in greeting frequency (20%)
        """
        self.data_file = Path(data_file)
        self.max_confidence_difference = max_confidence_difference
        self.data = self._load_data()
        
        # Ensure data directory exists
        self.data_file.parent.mkdir(exist_ok=True)
        
        logger.info(f"✅ Employee Fairness Tracker initialized")
        logger.info(f"   📊 Max allowed greeting frequency difference: {max_confidence_difference*100:.0f}%")
        logger.info(f"   📁 Data file: {self.data_file}")
    
    def _load_data(self) -> Dict:
        """Load fairness tracking data from file"""
        try:
            if self.data_file.exists():
                with open(self.data_file, 'r') as f:
                    data = json.load(f)
                logger.debug(f"📊 Loaded fairness data for {len(data.get('employees', {}))} employees")
                return data
        except Exception as e:
            logger.warning(f"⚠️ Could not load fairness data: {e}")
        
        # Default data structure
        return {
            "employees": {},
            "session_start": time.time(),
            "total_greetings": 0,
            "last_updated": time.time()
        }
    
    def _save_data(self):
        """Save fairness tracking data to file"""
        try:
            self.data["last_updated"] = time.time()
            with open(self.data_file, 'w') as f:
                json.dump(self.data, f, indent=2)
        except Exception as e:
            logger.error(f"❌ Could not save fairness data: {e}")
    
    def record_greeting(self, employee_id: str, employee_name: str, confidence: float, emotion: str = "neutral"):
        """
        Record a greeting for an employee
        
        Args:
            employee_id: Employee face ID
            employee_name: Employee display name
            confidence: Recognition confidence score
            emotion: Detected emotion
        """
        current_time = time.time()
        
        # Initialize employee data if new
        if employee_id not in self.data["employees"]:
            self.data["employees"][employee_id] = {
                "name": employee_name,
                "total_greetings": 0,
                "last_greeting": 0,
                "confidence_scores": [],
                "emotions": [],
                "first_seen": current_time,
                "greeting_times": []
            }
        
        # Update employee data
        emp_data = self.data["employees"][employee_id]
        emp_data["name"] = employee_name  # Update name in case it changed
        emp_data["total_greetings"] += 1
        emp_data["last_greeting"] = current_time
        emp_data["confidence_scores"].append(confidence)
        emp_data["emotions"].append(emotion)
        emp_data["greeting_times"].append(current_time)
        
        # Keep only last 100 records to prevent data bloat
        for key in ["confidence_scores", "emotions", "greeting_times"]:
            if len(emp_data[key]) > 100:
                emp_data[key] = emp_data[key][-100:]
        
        # Update global counters
        self.data["total_greetings"] += 1
        
        # Save data
        self._save_data()
        
        logger.debug(f"📊 Recorded greeting for {employee_name} (total: {emp_data['total_greetings']})")
    
    def calculate_fairness_score(self, employee_id: str, base_confidence: float) -> float:
        """
        Calculate fairness-weighted score for employee selection
        
        Args:
            employee_id: Employee face ID
            base_confidence: Base recognition confidence (0-1)
            
        Returns:
            Fairness-weighted score (higher = more fair to select)
        """
        current_time = time.time()
        
        # If employee not in data, give them high fairness (new employee boost)
        if employee_id not in self.data["employees"]:
            fairness_boost = 0.3  # 30% boost for new employees
            final_score = base_confidence + fairness_boost
            logger.debug(f"🆕 New employee boost: {employee_id} ({base_confidence:.2f} + {fairness_boost:.2f} = {final_score:.2f})")
            return min(final_score, 1.0)
        
        emp_data = self.data["employees"][employee_id]
        
        # Calculate fairness factors
        fairness_factors = {}
        
        # Factor 1: Time since last greeting (more time = higher fairness)
        time_since_last = current_time - emp_data["last_greeting"]
        if time_since_last > 3600:  # More than 1 hour
            fairness_factors["time_boost"] = 0.2
        elif time_since_last > 1800:  # More than 30 minutes
            fairness_factors["time_boost"] = 0.1
        elif time_since_last > 600:   # More than 10 minutes
            fairness_factors["time_boost"] = 0.05
        else:
            fairness_factors["time_boost"] = 0.0
        
        # Factor 2: Greeting frequency compared to others (less greeted = higher fairness)
        if len(self.data["employees"]) > 1:
            avg_greetings = sum(e["total_greetings"] for e in self.data["employees"].values()) / len(self.data["employees"])
            emp_greetings = emp_data["total_greetings"]
            
            if avg_greetings > 0:
                frequency_ratio = emp_greetings / avg_greetings
                if frequency_ratio < 0.5:    # Much less than average
                    fairness_factors["frequency_boost"] = 0.15
                elif frequency_ratio < 0.8:  # Less than average
                    fairness_factors["frequency_boost"] = 0.1
                elif frequency_ratio > 1.5:  # Much more than average
                    fairness_factors["frequency_boost"] = -0.1
                elif frequency_ratio > 1.2:  # More than average
                    fairness_factors["frequency_boost"] = -0.05
                else:
                    fairness_factors["frequency_boost"] = 0.0
            else:
                fairness_factors["frequency_boost"] = 0.0
        else:
            fairness_factors["frequency_boost"] = 0.0
        
        # Factor 3: Average confidence (lower avg confidence = small boost)
        if emp_data["confidence_scores"]:
            avg_confidence = sum(emp_data["confidence_scores"]) / len(emp_data["confidence_scores"])
            if avg_confidence < 0.7:
                fairness_factors["confidence_boost"] = 0.05
            else:
                fairness_factors["confidence_boost"] = 0.0
        else:
            fairness_factors["confidence_boost"] = 0.0
        
        # Calculate final fairness score
        total_fairness_boost = sum(fairness_factors.values())
        final_score = base_confidence + total_fairness_boost
        
        # Cap at 1.0 but allow negative boosts to go below base confidence
        final_score = max(min(final_score, 1.0), base_confidence - 0.15)
        
        logger.debug(f"⚖️ Fairness calc for {emp_data['name']}: {base_confidence:.2f} + {total_fairness_boost:.2f} = {final_score:.2f}")
        logger.debug(f"   Factors: {fairness_factors}")
        
        return final_score
    
    def select_fairest_employee(self, candidates: List[Dict]) -> Optional[Dict]:
        """
        Select the fairest employee from candidates based on fairness-weighted scores
        
        Args:
            candidates: List of candidate dicts with keys: face_id, name, confidence, emotion
            
        Returns:
            Selected employee dict or None if no suitable candidate
        """
        if not candidates:
            return None
        
        # Calculate fairness scores for all candidates
        scored_candidates = []
        for candidate in candidates:
            base_confidence = candidate["confidence"]
            
            # Skip if confidence too low (accuracy threshold) - increased to match recognition threshold
            if base_confidence < 0.75:
                logger.debug(f"❌ Skipping {candidate['name']} - confidence too low ({base_confidence:.2f})")
                continue
            
            fairness_score = self.calculate_fairness_score(candidate["face_id"], base_confidence)
            
            scored_candidates.append({
                **candidate,
                "fairness_score": fairness_score,
                "base_confidence": base_confidence
            })
        
        if not scored_candidates:
            logger.debug("❌ No candidates passed confidence threshold (0.75)")
            return None
        
        # Sort by fairness score (highest first)
        scored_candidates.sort(key=lambda x: x["fairness_score"], reverse=True)
        
        selected = scored_candidates[0]
        
        # Log selection reasoning
        logger.info(f"⚖️ FAIRNESS SELECTION: {selected['name']}")
        logger.info(f"   Base confidence: {selected['base_confidence']:.2f}")
        logger.info(f"   Fairness score: {selected['fairness_score']:.2f}")
        logger.info(f"   Candidates considered: {len(scored_candidates)}/{len(candidates)}")
        
        return selected
    
    def get_bias_report(self) -> Dict:
        """
        Generate bias monitoring report
        
        Returns:
            Dictionary with bias analysis metrics
        """
        if not self.data["employees"]:
            return {"status": "no_data", "employees": 0}
        
        employees = self.data["employees"]
        total_employees = len(employees)
        
        # Calculate greeting distribution
        greeting_counts = [emp["total_greetings"] for emp in employees.values()]
        total_greetings = sum(greeting_counts)
        
        if total_greetings == 0:
            return {"status": "no_greetings", "employees": total_employees}
        
        avg_greetings = total_greetings / total_employees
        max_greetings = max(greeting_counts)
        min_greetings = min(greeting_counts)
        
        # Calculate bias metrics
        if avg_greetings > 0:
            max_deviation = (max_greetings - avg_greetings) / avg_greetings
            min_deviation = (avg_greetings - min_greetings) / avg_greetings
            bias_level = max(max_deviation, min_deviation)
        else:
            bias_level = 0
        
        # Determine bias status
        if bias_level <= self.max_confidence_difference:
            bias_status = "fair"
        elif bias_level <= self.max_confidence_difference * 2:
            bias_status = "moderate_bias"
        else:
            bias_status = "high_bias"
        
        # Employee details
        employee_stats = []
        for emp_id, emp_data in employees.items():
            employee_stats.append({
                "id": emp_id,
                "name": emp_data["name"],
                "total_greetings": emp_data["total_greetings"],
                "percentage": (emp_data["total_greetings"] / total_greetings * 100) if total_greetings > 0 else 0,
                "avg_confidence": sum(emp_data["confidence_scores"]) / len(emp_data["confidence_scores"]) if emp_data["confidence_scores"] else 0,
                "last_greeting_minutes_ago": (time.time() - emp_data["last_greeting"]) / 60 if emp_data["last_greeting"] > 0 else None
            })
        
        employee_stats.sort(key=lambda x: x["total_greetings"], reverse=True)
        
        return {
            "status": bias_status,
            "total_employees": total_employees,
            "total_greetings": total_greetings,
            "avg_greetings_per_employee": avg_greetings,
            "bias_level_percentage": bias_level * 100,
            "max_allowed_bias_percentage": self.max_confidence_difference * 100,
            "employee_stats": employee_stats
        }
    
    def log_bias_report(self):
        """Log bias monitoring report"""
        report = self.get_bias_report()
        
        if report["status"] == "no_data":
            logger.info("📊 Bias Report: No employee data yet")
            return
        
        if report["status"] == "no_greetings":
            logger.info(f"📊 Bias Report: {report['total_employees']} employees registered, no greetings yet")
            return
        
        status_emoji = {
            "fair": "✅",
            "moderate_bias": "⚠️",
            "high_bias": "❌"
        }
        
        emoji = status_emoji.get(report["status"], "❓")
        
        logger.info(f"📊 {emoji} BIAS REPORT:")
        logger.info(f"   Status: {report['status'].upper()}")
        logger.info(f"   Employees: {report['total_employees']}")
        logger.info(f"   Total greetings: {report['total_greetings']}")
        logger.info(f"   Bias level: {report['bias_level_percentage']:.1f}% (max allowed: {report['max_allowed_bias_percentage']:.0f}%)")
        
        logger.info(f"   Employee breakdown:")
        for emp in report["employee_stats"][:5]:  # Show top 5
            logger.info(f"     - {emp['name']}: {emp['total_greetings']} greetings ({emp['percentage']:.1f}%)")
    
    def reset_daily_stats(self):
        """Reset daily statistics while keeping long-term fairness data"""
        logger.info("🔄 Resetting daily fairness statistics")
        
        # Keep employee records but reset daily counters
        for emp_data in self.data["employees"].values():
            # Keep historical data but reset daily metrics
            emp_data["daily_greetings"] = 0
        
        self.data["session_start"] = time.time()
        self._save_data()


# Global fairness tracker instance
_fairness_tracker = None

def get_fairness_tracker() -> EmployeeFairnessTracker:
    """Get global fairness tracker instance"""
    global _fairness_tracker
    if _fairness_tracker is None:
        _fairness_tracker = EmployeeFairnessTracker()
    return _fairness_tracker
