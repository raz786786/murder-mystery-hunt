---
title: Murder Mystery Hunt API
emoji: 🔍
colorFrom: red
colorTo: gray
sdk: docker
app_port: 7860
pinned: false
---

# Murder Mystery Society Hunt — FastAPI Backend

Hosted on **Hugging Face Spaces (Docker)** and connected to **Supabase** (PostgreSQL + Storage).

## Required Secrets in Hugging Face Spaces Settings
- `SUPABASE_URL`: Your Supabase project URL
- `SUPABASE_SERVICE_KEY`: Your Supabase `service_role` key
- `JWT_SECRET`: A strong random string for signing JWT tokens
- `ADMIN_USERNAME`: Initial admin login username (default: `admin`)
- `ADMIN_PASSWORD`: Initial admin password (change this!)
- `DEMO_MODE`: Set to `false` when connected to Supabase
- `ALLOWED_ORIGINS`: Your Vercel frontend URL (e.g. `https://your-app.vercel.app`)
