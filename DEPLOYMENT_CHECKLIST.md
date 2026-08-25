# SPDR Deployment Checklist

Complete this checklist before deploying SPDR to production to ensure system reliability, security, and performance.

## Pre-Deployment Testing

### 1. Run All Tests

- [ ] **Install test dependencies**
  ```bash
  cd backend
  pip install -r requirements.txt
  ```

- [ ] **Run comprehensive test suite**
  ```bash
  python run_tests.py
  ```
  - All tests must pass (unit, integration, model validation)
  - No critical warnings

- [ ] **Run performance tests**
  ```bash
  # Start backend server first
  uvicorn main:app --reload

  # In another terminal
  python tests/performance/test_performance.py
  ```
  - All endpoints < 1000ms average response time
  - No errors or timeouts

- [ ] **Manual smoke testing**
  - [ ] Frontend loads at http://localhost:3000
  - [ ] Matchweek page displays fixtures
  - [ ] Fixture detail page loads with complete analysis
  - [ ] Top 20 predictions display correctly
  - [ ] Top picks page shows EV rankings
  - [ ] Bankroll management works
  - [ ] All navigation links functional

### 2. Database Validation

- [ ] **Check database integrity**
  ```bash
  python tests/validate_model.py
  ```
  - Database has fixtures (>0)
  - Predictions exist
  - Probabilities valid (0-1 range)
  - Mathematical consistency checks pass

- [ ] **Verify data freshness**
  - [ ] Upcoming fixtures exist
  - [ ] Predictions are up-to-date
  - [ ] No stale data (>1 week old without updates)

- [ ] **Database backup tested**
  - [ ] Backup procedure documented
  - [ ] Restore procedure tested successfully

## Security Hardening

### 3. Environment Configuration

- [ ] **Create production environment file**
  ```bash
  cp backend/.env.example backend/.env.production
  ```

- [ ] **Set secure environment variables**
  - [ ] `DATABASE_URL` - production database path
  - [ ] `SECRET_KEY` - strong random key (min 32 chars)
  - [ ] `ALLOWED_ORIGINS` - specific frontend domains (no wildcards)
  - [ ] `ANTHROPIC_API_KEY` - valid API key if using AI features
  - [ ] Remove or disable debug flags

- [ ] **Secure sensitive files**
  ```bash
  chmod 600 backend/.env.production
  ```

### 4. CORS Configuration

- [ ] **Set `ALLOWED_ORIGINS` env var** to your deployed frontend URL(s)
  (comma-separated for multiple). `main.py` reads this via
  `settings.get_allowed_origins()` — no code change needed:
  ```
  ALLOWED_ORIGINS=https://yourdomain.com
  ```

### 5. API Rate Limiting

- [ ] **Add rate limiting middleware**
  - Consider using `slowapi` or similar
  - Protect against abuse and DDoS
  - Set reasonable limits (e.g., 100 requests/minute per IP)

### 6. Input Validation

- [ ] **Review all API endpoints**
  - All inputs validated with Pydantic models
  - SQL injection prevention (using SQLAlchemy ORM)
  - No arbitrary code execution paths

## Performance Optimization

### 7. Database Optimization

- [ ] **Ensure the database survives redeploys** — Railway's container filesystem
  is ephemeral. Either:
  - Attach a Railway **Postgres** plugin and set `DATABASE_URL` (already
    supported by `get_database_url()`), **or**
  - Attach a Railway **Volume** to the backend service — `get_database_url()`
    automatically points the default SQLite file at `RAILWAY_VOLUME_MOUNT_PATH`
    when that env var is present, so no code change is needed once the volume
    is attached.

- [ ] **Create database indexes**
  - Index on `fixture.match_date`
  - Index on `fixture.league_id`
  - Index on `prediction.fixture_id`
  - Index on `prediction.ev`

- [ ] **Database vacuuming (SQLite)**
  ```sql
  VACUUM;
  ANALYZE;
  ```

### 8. Caching Strategy

- [ ] **Implement response caching**
  - Cache fixture analysis (invalidate on data update)
  - Cache matchweek listings (5-minute TTL)
  - Cache top picks (10-minute TTL)
  - Consider Redis for distributed caching

- [ ] **Static asset caching**
  - Frontend build optimized
  - CDN for static assets (optional)

### 9. Frontend Production Build

- [ ] **Build optimized frontend**
  ```bash
  cd frontend
  npm run build
  ```
  - No build errors
  - Bundle size reasonable (<2MB initial load)

- [ ] **Test production build locally**
  ```bash
  npm start
  ```

## Monitoring and Logging

### 10. Health Check Endpoints

- [ ] **Verify health endpoints work**
  - [ ] `GET /health` - basic liveness check
  - [ ] `GET /health/detailed` - database connectivity
  - [ ] `GET /health/ready` - readiness check

- [ ] **Configure monitoring service**
  - [ ] Uptime monitoring (e.g., UptimeRobot, Pingdom)
  - [ ] Alert on health check failures
  - [ ] Alert on high error rates

### 11. Logging Configuration

- [ ] **Set up structured logging**
  ```python
  import logging
  logging.basicConfig(
      level=logging.INFO,
      format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
  )
  ```

- [ ] **Log critical events**
  - API errors (500s)
  - Database connection failures
  - Prediction generation failures
  - Authentication failures

- [ ] **Log rotation configured**
  - Prevent disk space issues
  - Keep last 30 days of logs

### 12. Error Tracking

- [ ] **Integrate error tracking service (optional)**
  - Sentry, Rollbar, or similar
  - Automatic error reporting
  - Stack trace capture

## Infrastructure Setup

### 13. Server Configuration

- [ ] **Select hosting platform**
  - Options: Railway, Render, DigitalOcean, AWS, GCP, Azure
  - Ensure supports Python 3.10+ and Node.js 18+

- [ ] **Server specifications adequate**
  - Minimum: 1GB RAM, 1 CPU core
  - Recommended: 2GB RAM, 2 CPU cores
  - Disk space: 10GB+ (for database growth)

- [ ] **Install system dependencies**
  ```bash
  # System packages
  sudo apt-get update
  sudo apt-get install python3.10 python3-pip nodejs npm
  ```

### 14. Database Deployment

- [ ] **Production database setup**
  - SQLite: ensure file permissions correct
  - Or migrate to PostgreSQL for better concurrency

- [ ] **Database migration plan**
  - Document schema
  - Alembic migrations (if using)
  - Rollback procedure

### 15. Process Management

- [ ] **Configure process manager**
  - Use systemd, supervisor, or PM2
  - Auto-restart on failure
  - Start on system boot

- [ ] **Example systemd service** (backend):
  ```ini
  [Unit]
  Description=SPDR Backend API
  After=network.target

  [Service]
  Type=simple
  User=www-data
  WorkingDirectory=/var/www/spdr/backend
  Environment="PATH=/var/www/spdr/backend/venv/bin"
  ExecStart=/var/www/spdr/backend/venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000
  Restart=always

  [Install]
  WantedBy=multi-user.target
  ```

### 16. Reverse Proxy Setup

- [ ] **Configure Nginx or Apache**
  ```nginx
  # Example Nginx config
  server {
      listen 80;
      server_name yourdomain.com;

      # Frontend
      location / {
          proxy_pass http://localhost:3000;
          proxy_http_version 1.1;
          proxy_set_header Upgrade $http_upgrade;
          proxy_set_header Connection 'upgrade';
          proxy_set_header Host $host;
          proxy_cache_bypass $http_upgrade;
      }

      # Backend API
      location /api {
          proxy_pass http://localhost:8000;
          proxy_set_header Host $host;
          proxy_set_header X-Real-IP $remote_addr;
      }

      # Health checks
      location /health {
          proxy_pass http://localhost:8000;
      }
  }
  ```

### 17. SSL/TLS Certificate

- [ ] **Install SSL certificate**
  - Use Let's Encrypt (free)
  - Or use hosting platform's SSL
  ```bash
  sudo certbot --nginx -d yourdomain.com
  ```

- [ ] **Force HTTPS redirect**
  - All HTTP traffic redirects to HTTPS

## Deployment Execution

### 18. Deploy Backend

- [ ] **Upload backend code**
  ```bash
  git clone https://github.com/yourrepo/spdr.git
  cd spdr/backend
  python -m venv venv
  source venv/bin/activate
  pip install -r requirements.txt
  ```

- [ ] **Set environment variables**
  ```bash
  cp .env.production .env
  # Edit .env with production values
  ```

- [ ] **Initialize database**
  ```bash
  python -m app.db.seed  # If seeding production data
  ```

- [ ] **Start backend service**
  ```bash
  uvicorn main:app --host 0.0.0.0 --port 8000
  # Or use systemd/supervisor
  ```

### 19. Deploy Frontend

- [ ] **Upload frontend code**
  ```bash
  cd ../frontend
  npm install
  ```

- [ ] **Configure API endpoint**
  - Update `lib/api.ts` with production API URL
  - Or use environment variable

- [ ] **Build and start**
  ```bash
  npm run build
  npm start
  # Or use PM2: pm2 start npm --name "spdr-frontend" -- start
  ```

### 20. Post-Deployment Verification

- [ ] **Test all health endpoints**
  ```bash
  curl https://yourdomain.com/health
  curl https://yourdomain.com/health/detailed
  curl https://yourdomain.com/health/ready
  ```

- [ ] **Test API endpoints**
  ```bash
  curl https://yourdomain.com/api/fixtures/matchweek?days_ahead=7
  ```

- [ ] **Test frontend**
  - Visit https://yourdomain.com
  - Navigate through all pages
  - Check browser console for errors

- [ ] **Load testing** (optional but recommended)
  ```bash
  # Use Apache Bench or similar
  ab -n 1000 -c 10 https://yourdomain.com/api/fixtures/matchweek?days_ahead=7
  ```

## Ongoing Maintenance

### 21. Monitoring Setup

- [ ] **Set up monitoring alerts**
  - Email/SMS on downtime
  - Alert on high error rates (>5%)
  - Alert on slow responses (>2s avg)

- [ ] **Create monitoring dashboard**
  - Uptime percentage
  - Response times
  - Error rates
  - Database size

### 22. Backup Automation

- [ ] **Schedule automated backups**
  ```bash
  # Example cron job (daily at 2 AM)
  0 2 * * * cp /var/www/spdr/backend/spdr.db /backups/spdr_$(date +\%Y\%m\%d).db
  ```

- [ ] **Test restore procedure**
  - Document restore steps
  - Verify backups are valid

### 23. Update Strategy

- [ ] **Document update procedure**
  1. Run tests in staging
  2. Create database backup
  3. Deploy new code
  4. Run migrations
  5. Verify health checks
  6. Rollback plan if issues

- [ ] **Schedule maintenance windows**
  - Low-traffic periods for updates
  - Notify users of planned maintenance

### 24. Documentation

- [ ] **Create operations runbook**
  - How to deploy
  - How to rollback
  - Common issues and solutions
  - Contact information

- [ ] **API documentation**
  - FastAPI auto-docs at `/docs`
  - Ensure accessible or documented separately

## Final Pre-Launch Checklist

Before going live, verify:

- [ ] ✅ All tests passing
- [ ] ✅ Security hardening complete
- [ ] ✅ Performance acceptable (<1s response times)
- [ ] ✅ Monitoring configured
- [ ] ✅ Backups automated
- [ ] ✅ SSL certificate installed
- [ ] ✅ Domain configured correctly
- [ ] ✅ Health checks responding
- [ ] ✅ Error tracking set up
- [ ] ✅ Documentation complete

## Post-Launch

- [ ] **Monitor for first 24 hours**
  - Watch error logs
  - Check performance metrics
  - Respond to issues immediately

- [ ] **Gather user feedback**
  - Monitor user reports
  - Track usage patterns
  - Identify improvement areas

- [ ] **Plan first maintenance window**
  - Schedule for low traffic period
  - Prepare updates and fixes

---

## Quick Command Reference

### Run all tests
```bash
cd backend
python run_tests.py
```

### Run performance tests
```bash
python tests/performance/test_performance.py --url https://yourdomain.com
```

### Validate model
```bash
python tests/validate_model.py
```

### Check health
```bash
curl https://yourdomain.com/health/detailed
```

### View logs (systemd)
```bash
sudo journalctl -u spdr-backend -f
```

### Restart services
```bash
sudo systemctl restart spdr-backend
pm2 restart spdr-frontend
```

---

**Remember**: Never deploy without testing. Always have a rollback plan. Monitor closely after deployment.

Good luck with your deployment! 🚀
