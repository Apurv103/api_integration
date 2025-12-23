# Decoda Health API Integration

Normalized, idempotent database sync for Decoda Health platform.

## 🚀 Quick Start

```bash
# 1. Configure
cp config.example.json config.json
# Edit config.json with your credentials

# 2. Start database
docker-compose up -d

# 3. Sync data
python3 sync_normalized.py
```

## 📚 Documentation

See **[README_NORMALIZED.md](README_NORMALIZED.md)** for complete documentation.

## ✨ Features

- ✅ **NO JSON/JSONB** - Fully normalized relational database
- ✅ **Idempotent** - Safe to run multiple times
- ✅ **Configuration-driven** - Easy auth updates via `config.json`
- ✅ **18 Normalized Tables** - Proper foreign keys and relationships
- ✅ **Production Ready** - Tested and verified

## 📁 Project Structure

```
example/
├── config.json              # Your credentials (gitignored)
├── config.example.json      # Template
├── sync_normalized.py       # Main sync script
├── init_normalized.sql      # Database schema (18 tables)
├── docker-compose.yml       # PostgreSQL container
├── requirements.txt         # Python dependencies
└── README_NORMALIZED.md     # Complete documentation
```

## 🔐 Security

- `config.json` is gitignored (contains credentials)
- Use `config.example.json` as template
- Never commit credentials to version control

## 📊 Current Status

After sync:
- 100 patients
- 475 measurements
- 179 medications
- 25 providers
- 3 services
- 2 locations
- 1 appointment
- **800+ total records across 18 normalized tables**

---

**For detailed documentation, see [README_NORMALIZED.md](README_NORMALIZED.md)**

