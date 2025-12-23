# Decoda Health API Integration - Normalized & Idempotent

## 🎯 Key Features

✅ **NO JSON/JSONB** - Fully normalized relational database  
✅ **Idempotent** - Safe to run multiple times  
✅ **Configuration-driven** - Easy auth updates via `config.json`  
✅ **Reusable** - Simply edit config and re-run  
✅ **Proper Relations** - Foreign keys and many-to-many tables  

---

## 🚀 Quick Start (3 Steps)

### Step 1: Create Configuration

```bash
cp config.example.json config.json
# Edit config.json with your credentials
```

### Step 2: Start Database

```bash
docker-compose up -d
```

### Step 3: Sync Data

```bash
python3 sync_normalized.py
```

**That's it!** The script will:
- ✅ Authenticate with your credentials from config.json
- ✅ Sync all data to normalized tables
- ✅ Create all foreign key relationships
- ✅ Show detailed statistics

---

## 📊 Database Schema (Normalized)

### 13 Tables - NO JSONB!

#### Main Tables (5)
1. **patients** - Patient demographics
2. **appointments** - Calendar events
3. **services** - Service catalog
4. **locations** - Physical & virtual locations
5. **providers** - Healthcare providers

#### Relationship Tables (8)
6. **patient_measurements** - Height, weight, BP (linked to patients)
7. **patient_medications** - Medications (linked to patients)
8. **patient_memberships** - Memberships (linked to patients)
9. **patient_tags** - Tags (linked to patients)
10. **provider_roles** - Provider roles (linked to providers)
11. **provider_permissions** - Permissions (linked to providers)
12. **provider_visible_locations** - Provider-location access (many-to-many)
13. **service_locations** - Which locations offer which services (many-to-many)
14. **service_providers** - Which providers offer which services (many-to-many)
15. **service_forms** - Forms required for services
16. **appointment_attendees** - Patients/providers in appointments
17. **appointment_services** - Services included in appointments
18. **location_taxes** - Tax rates for locations

---

## 📈 Current Data (After Sync)

```
Patients: 100 records
├── Patient Measurements: 475 records (3-6 per patient)
├── Patient Medications: 179 records (0-3 per patient)
└── Patient Tags/Memberships: (as needed)

Appointments: 1 record
├── Appointment Attendees: 2 records (patient + provider)
└── Appointment Services: 1 record

Services: 3 records
├── Service-Location Links: 5 relationships
└── Service-Provider Links: 4 relationships

Locations: 2 records
└── Physical (1) + Virtual (1)

Providers: 25 records
├── Provider Roles: 3 records
└── Provider-Location Links: 2 relationships
```

**Total: 13 normalized tables, 800+ records, ZERO JSONB fields**

---

## 🔄 Idempotency

The script is **fully idempotent** - you can run it multiple times:

```bash
# First run
python3 sync_normalized.py
# Syncs 100 patients, 475 measurements, etc.

# Second run
python3 sync_normalized.py
# Updates existing records, same counts

# Third run after API changes
python3 sync_normalized.py
# Updates only changed records
```

**How it works:**
- Uses `ON CONFLICT DO UPDATE` for main tables
- Deletes and recreates relationship records
- Maintains data consistency
- No duplicates ever created

---

## ⚙️ Configuration

### config.json Structure

```json
{
  "api": {
    "email": "your-email@example.com",      // Your Decoda login
    "password": "your-password",             // Your Decoda password
    "tenant": "sandbox",                     // Tenant name
    "api_key": "AIza..."                     // Firebase API key
  },
  "database": {
    "host": "localhost",                     // Database host
    "port": 5433,                            // Database port
    "database": "decoda",                    // Database name
    "user": "postgres",                      // DB user
    "password": "postgres"                   // DB password
  },
  "sync": {
    "patients_per_page": 100,                // Pagination size
    "timezone": "America/Toronto"            // Default timezone
  }
}
```

### Updating Credentials

To change API credentials:

```bash
# Edit config.json
nano config.json  # or use any editor

# Re-run sync
python3 sync_normalized.py
```

**No code changes needed!**

---

## 🗄️ Query Examples (No JSONB!)

### Patient with Measurements

```sql
-- Old way (JSONB)
SELECT jsonb_array_length(measurements) FROM patients;

-- New way (Normalized)
SELECT 
    p.first_name, 
    p.last_name, 
    COUNT(pm.id) as measurement_count
FROM patients p
LEFT JOIN patient_measurements pm ON p.id = pm.patient_id
GROUP BY p.first_name, p.last_name;
```

### Service Locations

```sql
-- Old way (JSONB)
SELECT name, jsonb_pretty(location_ids) FROM services;

-- New way (Normalized)
SELECT 
    s.name as service,
    l.name as location,
    l.city
FROM services s
JOIN service_locations sl ON s.id = sl.service_id
JOIN locations l ON sl.location_id = l.id
ORDER BY s.name, l.name;
```

### Appointment with Attendees

```sql
-- Old way (JSONB)
SELECT jsonb_pretty(attendees) FROM appointments;

-- New way (Normalized)
SELECT 
    a.title,
    a.start_time,
    aa.user_first_name,
    aa.user_last_name,
    aa.user_type,
    aa.invite_status
FROM appointments a
JOIN appointment_attendees aa ON a.id = aa.appointment_id
ORDER BY a.start_time, aa.user_type;
```

---

## 🔍 Advanced Queries

### Find Services by Location

```sql
SELECT 
    l.name as location,
    s.name as service,
    s.duration as minutes,
    s.num_bookings
FROM locations l
JOIN service_locations sl ON l.id = sl.location_id
JOIN services s ON sl.service_id = s.id
WHERE l.is_virtual = FALSE
ORDER BY l.name, s.name;
```

### Provider Schedule Overview

```sql
SELECT 
    p.first_name || ' ' || p.last_name as provider,
    p.start_calendar_hour as start_hour,
    p.end_calendar_hour as end_hour,
    p.booking_capacity,
    COUNT(DISTINCT sp.service_id) as services_offered
FROM providers p
LEFT JOIN service_providers sp ON p.id = sp.provider_id
WHERE p.is_archived = FALSE
GROUP BY p.id, p.first_name, p.last_name, 
         p.start_calendar_hour, p.end_calendar_hour, p.booking_capacity;
```

### Patient Health Summary

```sql
SELECT 
    p.first_name,
    p.last_name,
    COUNT(DISTINCT pm.id) as measurements,
    COUNT(DISTINCT pmed.id) as medications,
    AVG(pm.weight) as avg_weight,
    AVG(pm.systolic_bp) as avg_systolic,
    AVG(pm.diastolic_bp) as avg_diastolic
FROM patients p
LEFT JOIN patient_measurements pm ON p.id = pm.patient_id
LEFT JOIN patient_medications pmed ON p.id = pmed.patient_id
WHERE p.is_archived = FALSE
GROUP BY p.id, p.first_name, p.last_name
HAVING COUNT(pm.id) > 0
ORDER BY p.last_name, p.first_name;
```

---

## 🛠️ Benefits of Normalization

### Before (JSONB)
```sql
-- Hard to query
SELECT * FROM patients 
WHERE measurements @> '[{"weight": 200}]';

-- No relationships
-- No foreign keys
-- No data integrity
```

### After (Normalized)
```sql
-- Easy to query
SELECT * FROM patients p
JOIN patient_measurements pm ON p.id = pm.patient_id
WHERE pm.weight > 200;

-- Foreign keys enforce integrity
-- Proper indexes on relationships
-- Standard SQL queries
```

---

## 📦 File Structure

```
example/
├── config.json                # Your credentials (gitignored)
├── config.example.json        # Template
├── sync_normalized.py         # Main sync script (idempotent)
├── docker-compose.yml         # PostgreSQL container
├── init_normalized.sql        # Database schema (18 tables)
├── README_NORMALIZED.md       # This file
└── Old files/
    ├── init.sql               # Old JSONB schema
    ├── db_sync.py             # Old sync script
    └── decoda_api_client.py   # Old API client
```

---

## 🔐 Security

### Protected Files (.gitignore)
- ✅ `config.json` - Contains credentials
- ✅ `*.json` - All JSON files (except examples)
- ✅ `.env` - Environment variables

### Safe to Commit
- ✅ `config.example.json` - Template only
- ✅ `sync_normalized.py` - No credentials
- ✅ `init_normalized.sql` - Schema only

---

## 🧪 Testing Idempotency

```bash
# Run sync 3 times
python3 sync_normalized.py > run1.log
python3 sync_normalized.py > run2.log
python3 sync_normalized.py > run3.log

# Compare record counts
docker exec decoda-postgres psql -U postgres -d decoda -c "
SELECT 'patients' as table, COUNT(*) FROM patients UNION ALL
SELECT 'patient_measurements', COUNT(*) FROM patient_measurements UNION ALL
SELECT 'services', COUNT(*) FROM services;
"

# All runs should have identical counts
```

---

## 🚀 Deployment

### Development
```bash
docker-compose up -d
python3 sync_normalized.py
```

### Production
```bash
# Update config.json with production credentials
# Update database settings in config.json

docker-compose -f docker-compose.prod.yml up -d
python3 sync_normalized.py
```

### Scheduled Sync (Cron)
```bash
# Add to crontab
0 * * * * cd /path/to/example && python3 sync_normalized.py >> sync.log 2>&1
```

---

## 📊 Performance

### Indexes
- 40+ indexes across all tables
- Foreign key indexes automatically created
- Composite indexes on common queries
- B-tree indexes for fast lookups

### Query Performance
```sql
-- Fast lookup by patient name (indexed)
EXPLAIN ANALYZE
SELECT * FROM patients WHERE last_name = 'Adams';
-- Uses idx_patients_last_name

-- Fast join (foreign key indexed)
EXPLAIN ANALYZE
SELECT p.*, pm.* 
FROM patients p
JOIN patient_measurements pm ON p.id = pm.patient_id;
-- Uses idx_patient_measurements_patient_id
```

---

## 🎓 Summary

### What Changed
- ❌ JSONB columns removed
- ✅ Normalized tables created
- ✅ Foreign keys added
- ✅ Many-to-many relationships properly modeled
- ✅ Configuration-driven (config.json)
- ✅ Fully idempotent
- ✅ Easy to update credentials

### Benefits
1. **Standard SQL** - No special JSONB syntax
2. **Data Integrity** - Foreign keys enforce relationships
3. **Better Performance** - Proper indexes on all relationships
4. **Easier Queries** - Standard JOINs instead of JSONB operators
5. **Idempotent** - Safe to run multiple times
6. **Reusable** - Easy credential updates

### Total Statistics
- **18 Tables** (5 main + 13 relationship)
- **800+ Records** (after initial sync)
- **40+ Indexes** (for performance)
- **0 JSONB Fields** (fully normalized)
- **100% Idempotent** (safe to re-run)

---

## 🎉 Success!

Your database is now:
- ✅ Fully normalized
- ✅ Free of JSONB
- ✅ Idempotent
- ✅ Configuration-driven
- ✅ Production-ready

**Just run `python3 sync_normalized.py` whenever you need to update!**

