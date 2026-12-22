from datetime import datetime
from supabase import create_client, Client
from config import Config

class Database:
    def __init__(self):
        # 1. Connect securely to Supabase
        self.client: Client = create_client(Config.SUPABASE_URL, Config.SUPABASE_KEY)
        
        # 2. Local memory cache for ultra-fast analytics and non-critical dashboard flags
        self.customers = {}
        self.current_status = "SAFE"
        self.people_count = 0

    def add_log(self, event_type, details):
        log_entry = {
            "event": event_type,
            "details": details,
            "time": datetime.utcnow().isoformat()
        }
        try:
            # General telemetry to logs table
            self.client.table("logs").insert(log_entry).execute()
            print(f"✅ Supabase Logged: {event_type}")
        except Exception as e:
            pass
            
        return log_entry
        
    def add_incident(self, event_type, details):
        incident_entry = {
            "incident_type": event_type,
            "severity": details.get("severity", "high" if "FIRE" in event_type else "medium"),
            "store_id": getattr(Config, "STORE_ID", "STR-001"),
            "camera_id": 1,
            "zone": details.get("zone", "unknown"),
            "confidence": float(details.get("confidence", 0.99)),
            "clip_url": details.get("clip_url", ""),
            "suspect_ids": details.get("suspect_ids", []),
            "details": details,
            "created_at": datetime.utcnow().isoformat()
        }
        try:
            self.client.table("incidents").insert(incident_entry).execute()
        except Exception as e:
            print(f"❌ Supabase Incident Insert Error: {e}")
            
    def add_zone_telemetry(self, ai_data):
        # Calculate zone counts from raw 'zones' dict
        zones = ai_data.get("zones", {})
        zone_counts = {}
        for uid, zn in zones.items():
            zone_counts[zn] = zone_counts.get(zn, 0) + 1
            
        telemetry_entry = {
            "camera_id": ai_data.get("camera_id", 1),
            "frame_number": ai_data.get("frame_number", 0),
            "timestamp": datetime.utcnow().isoformat(),
            "people_count": ai_data.get("people_count", 0),
            "zone_counts": zone_counts,
            "zone_dwell_times": ai_data.get("zone_dwell_times", {}),
            "roles": ai_data.get("roles", {}),
            "theft": ai_data.get("theft", False),
            "fire": ai_data.get("fire", False),
            "smoke": ai_data.get("smoke", False),
            "fire_confidence": float(ai_data.get("confidence", 0.0))
        }
        try:
            self.client.table("zone_telemetry").insert(telemetry_entry).execute()
        except Exception as e:
            pass

    def get_logs(self, limit=50):
        try:
            # Now queries your real database instead of memory
            response = self.client.table("logs").select("*").order("time", desc=True).limit(limit).execute()
            return response.data
        except Exception as e:
            print(f"❌ Supabase Fetch Error: {e}")
            return []

    def update_status(self, new_status, count=None):
        self.current_status = new_status
        if count is not None:
            self.people_count = count

    def upsert_customer(self, cid, status="ACTIVE"):
        now_iso = datetime.utcnow().isoformat()
        
        # Keep our internal cache updated
        if cid not in self.customers:
            self.customers[cid] = {
                "customer_id": cid,
                "first_seen": now_iso,
                "last_seen": now_iso,
                "status": status,
                "dwell_time": 0
            }
            try:
                # First time tracking this person -> INSERT
                self.client.table("customers").insert(self.customers[cid]).execute()
            except Exception as e:
                pass
        else:
            first_seen_time = datetime.fromisoformat(self.customers[cid]["first_seen"])
            current_time = datetime.fromisoformat(now_iso)
            dwell = (current_time - first_seen_time).total_seconds()
            
            self.customers[cid]["last_seen"] = now_iso
            self.customers[cid]["status"] = status
            self.customers[cid]["dwell_time"] = dwell
            try:
                # Person moved/updated -> UPDATE their row without crashing constraints
                self.client.table("customers").update({
                    "last_seen": now_iso, 
                    "status": status,
                    "dwell_time": dwell
                }).eq("customer_id", cid).execute()
            except Exception as e:
                pass

    def upsert_employee(self, emp_id, zone="unknown"):
        now_iso = datetime.utcnow().isoformat()
        try:
            # Simple upsert check via select (for SQLite/Supabase safety)
            res = self.client.table("employees").select("id").eq("id", emp_id).execute()
            if res.data:
                self.client.table("employees").update({
                    "last_seen": now_iso,
                    "zone": zone,
                    "status": "active"
                }).eq("id", emp_id).execute()
            else:
                self.client.table("employees").insert({
                    "id": str(emp_id),
                    "name": f"Staff-{emp_id}",
                    "store_id": getattr(Config, "STORE_ID", "STR-001"),
                    "role": "Floor Associate",
                    "zone": zone,
                    "created_at": now_iso,
                    "last_seen": now_iso
                }).execute()
        except Exception:
            pass

# Singleton exported so the rest of the app doesn't need to reconnect
db = Database()
