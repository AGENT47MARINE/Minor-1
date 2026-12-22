from database.db import db
from services.alert_service import trigger_alert
from services.tracking_service import update_customer_tracking
from config import Config
import time

last_telemetry_time = 0

def process_detection_event(ai_data):
    """
    Core brain: Receives AI payload, makes decisions, triggers alerts, and logs data.
    """
    theft_detected = ai_data.get("theft", False)
    unauthorized_zone = ai_data.get("unauthorized_access", False)
    people_count = ai_data.get("people_count", 0)
    tracked_ids = ai_data.get("tracked_ids", [])
    
    # New Modules
    fire_detected = ai_data.get("fire", False)
    thermal_temp = ai_data.get("thermal_temp", 25)
    cross_sell = ai_data.get("cross_sell_opportunity", False)
    clip_url = ai_data.get("http_clip_url", ai_data.get("clip_url", "http://camera-node.local/clip.mp4"))
    absolute_clip_path = ai_data.get("absolute_clip_path", "")
    
    # 1. Provide Tracking & Unattended Logic
    if tracked_ids:
        update_customer_tracking(
            tracked_ids, 
            roles=ai_data.get("roles", {}), 
            zones=ai_data.get("objects", {})
        )
        
        # Check if anyone has been standing around for 5+ minutes!
        for cid in tracked_ids:
            c_data = db.customers.get(str(cid), {})
            if c_data.get("dwell_time", 0) > Config.UNATTENDED_TIME_THRESHOLD:
                # Dispatch Unattended Alert instantly!
                unat_details = {"customer_id": cid, "wait_time_secs": c_data.get("dwell_time")}
                db.add_log("CUSTOMER_UNATTENDED", unat_details)
                trigger_alert("CUSTOMER_UNATTENDED", unat_details)
        
    # 2. Priority Event Pipeline
    event = "SAFE"
    details = {}
    
    if fire_detected:
        event = "FIRE_DETECTED"
        details = {
            "confidence": ai_data.get("confidence", 0.99), 
            "type": "visual", 
            "clip_url": clip_url,
            "absolute_clip_path": absolute_clip_path,
            "people_details": ai_data.get("people_details", "No specific people details available.")
        }
    elif thermal_temp > Config.THERMAL_SPIKE_THRESHOLD:
        event = "THERMAL_ALERT"
        details = {
            "temperature": thermal_temp, 
            "sensor": "ESP32", 
            "clip_url": clip_url,
            "people_details": ai_data.get("people_details", "Therma-spike detected in populated zone.")
        }
    elif theft_detected:
        event = "THEFT_DETECTED"
        details = {
            "confidence": ai_data.get("confidence", 0.99),
            "clip_url": clip_url,
            "absolute_clip_path": absolute_clip_path,
            "suspect_ids": list(ai_data.get("roles", {}).keys()), # Just pass active IDs for now
            "suspect_details": ai_data.get("suspect_details", [])
        }
    elif cross_sell:
        event = "CROSS_SELL_OPPORTUNITY"
        details = {"target_ids": tracked_ids, "action": "Staff assistance recommended"}
    elif unauthorized_zone:
        event = "UNAUTHORIZED_ACCESS"
        details = {"zone": ai_data.get("zone", "RESTRICTED")}
    elif people_count > Config.CROWD_DENSITY_THRESHOLD:
        event = "CROWD_DENSITY_WARNING"
        details = {"count": people_count}
        
    # 3. Handle state and alerts
    db.update_status(event, count=people_count)
    
    # Supabase Schema Throttler: Only insert zone telemetry every 3 seconds to avoid crushing the DB
    global last_telemetry_time
    now_ts = time.time()
    if now_ts - last_telemetry_time > 3.0:
        db.add_zone_telemetry(ai_data)
        last_telemetry_time = now_ts
    
    if event != "SAFE":
        if event in ["THEFT_DETECTED", "FIRE_DETECTED"]:
            db.add_incident(event, details)
        else:
            db.add_log(event, details)
        trigger_alert(event, details)
    elif db.current_status != "SAFE":
        trigger_alert("SAFE", {})
        
    return event
