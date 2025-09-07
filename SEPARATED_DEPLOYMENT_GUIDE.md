# Separated VOIP Services Deployment Guide

This guide explains how to deploy your VOIP system as two separate services that can communicate with each other remotely.

## Architecture Overview

The separated deployment consists of:

1. **Flask Web Service** - Main web interface and dashboard
2. **AGI Bridge Service** - Handles call bridging with Asterisk
3. **Shared Database** - PostgreSQL database for both services
4. **Asterisk Server** - Your existing Asterisk PBX

## Communication Flow

```
Asterisk → AGI Bridge Service → Flask Web Service → Database
    ↓              ↓                    ↓
  Calls      Bridge Commands      Web Interface
```

## Prerequisites

1. **Render Account** - Sign up at [render.com](https://render.com)
2. **Render CLI** - Download and install from [render.com/docs/cli](https://render.com/docs/cli) or use the web interface for deployment
3. **Asterisk Server** - Your existing PBX system
4. **Database Access** - PostgreSQL database (can be hosted on Render)

## Deployment Steps

### Step 1: Prepare Your Code

Ensure you have these files in your project:

- `app_production_separated.py` - Flask web service
- `simple_agi_server_bridge_production.py` - AGI bridge service
- `render-flask-web.yaml` - Flask service configuration
- `render-agi-bridge.yaml` - AGI service configuration
- `requirements_production.txt` - Flask dependencies
- `requirements_agi.txt` - AGI service dependencies

### Step 2: Deploy Flask Web Service

**Option A: Using Render CLI (if installed):**
1. **Login to Render CLI:**
   ```bash
   render login
   ```

2. **Deploy Flask Web Service:**
   ```bash
   render deploy --service voip-flask-web
   ```

**Option B: Using Render Web Interface (Recommended):**
1. **Go to [render.com](https://render.com) and sign in**
2. **Click "New +" → "Web Service"**
3. **Connect your GitHub repository or upload your code**
4. **Configure the service:**
   - **Name:** `voip-flask-web`
   - **Environment:** `Python 3`
   - **Build Command:** `pip install -r requirements_production.txt`
   - **Start Command:** `python app_production_separated.py`
   - **Use the `render-flask-web.yaml` configuration file**

3. **Note the service URL** (e.g., `https://voip-flask-web.onrender.com`)

### Step 3: Deploy AGI Bridge Service

**Option A: Using Render CLI (if installed):**
1. **Deploy AGI Bridge Service:**
   ```bash
   render deploy --service voip-agi-bridge
   ```

**Option B: Using Render Web Interface (Recommended):**
1. **Go to [render.com](https://render.com) and sign in**
2. **Click "New +" → "Web Service"**
3. **Connect your GitHub repository or upload your code**
4. **Configure the service:**
   - **Name:** `voip-agi-bridge`
   - **Environment:** `Python 3`
   - **Build Command:** `pip install -r requirements_agi.txt`
   - **Start Command:** `python simple_agi_server_bridge_production.py`
   - **Use the `render-agi-bridge.yaml` configuration file**

2. **Note the service URL** (e.g., `https://voip-agi-bridge.onrender.com`)

### Step 4: Update Environment Variables

After both services are deployed, update their environment variables:

#### Flask Web Service Environment Variables:
- `AGI_BRIDGE_SERVER_URL`: `https://voip-agi-bridge.onrender.com`
- `DATABASE_URL`: Your PostgreSQL connection string
- `ASTERISK_AMI_HOST`: Your Asterisk server IP
- `ASTERISK_AMI_PORT`: `5038`
- `ASTERISK_AMI_USERNAME`: `admin`
- `ASTERISK_AMI_SECRET`: `admin`

#### AGI Bridge Service Environment Variables:
- `FLASK_WEB_URL`: `https://voip-flask-web.onrender.com`
- `AGI_HOST`: `0.0.0.0`
- `AGI_PORT`: `$PORT` (Render will set this)
- `ASTERISK_AMI_HOST`: Your Asterisk server IP
- `ASTERISK_AMI_PORT`: `5038`
- `ASTERISK_AMI_USERNAME`: `admin`
- `ASTERISK_AMI_SECRET`: `admin`

### Step 5: Update Asterisk Configuration

1. **Create new extensions.conf:**
   ```ini
   ; Extension 1412 - Flask VOIP System with Remote AGI Bridge
   exten => 1412,1,NoOp(Call forwarding to Flask VOIP System - Extension 1412)
   exten => 1412,n,Answer()
   exten => 1412,n,Wait(1)
   exten => 1412,n,AGI(agi://voip-agi-bridge.onrender.com)
   exten => 1412,n,Set(BRIDGE_CALL_ID=${BRIDGE_CALL_ID})
   exten => 1412,n,Set(BRIDGE_STATUS=${BRIDGE_STATUS})
   exten => 1412,n,Wait(30)
   exten => 1412,n,Playback(beep)
   exten => 1412,n,Wait(30)
   exten => 1412,n,Playback(beep)
   exten => 1412,n,Wait(30)
   exten => 1412,n,Playback(beep)
   exten => 1412,n,Wait(30)
   exten => 1412,n,Hangup()
   ```

2. **Reload Asterisk dialplan:**
   ```bash
   asterisk -rx "dialplan reload"
   ```

### Step 6: Test the Deployment

1. **Test Flask Web Service:**
   ```bash
   curl https://voip-flask-web.onrender.com/health
   ```

2. **Test AGI Bridge Service:**
   ```bash
   curl https://voip-agi-bridge.onrender.com/health
   ```

3. **Test with a real call:**
   - Call extension 1412 from your softphone
   - Check the Flask web interface for incoming calls
   - Test call bridging functionality

## Service URLs and Communication

### Flask Web Service Endpoints:
- `/` - Main dashboard
- `/calls` - Call management interface
- `/asterisk/extension1412` - Receives call notifications from AGI service
- `/asterisk/bridge_call` - Handles call bridging requests
- `/asterisk/active_calls` - Lists active calls
- `/health` - Health check endpoint

### AGI Bridge Service Endpoints:
- `/health` - Health check endpoint
- `/bridge` - Handles bridge requests from Flask service

## Troubleshooting

### Common Issues:

1. **Services can't communicate:**
   - Check environment variables are set correctly
   - Verify service URLs are accessible
   - Check firewall settings

2. **Database connection issues:**
   - Verify DATABASE_URL is correct
   - Check database permissions
   - Ensure database is accessible from Render

3. **Asterisk connection issues:**
   - Verify AMI credentials
   - Check network connectivity
   - Ensure Asterisk server is accessible

### Debugging Commands:

```bash
# Check service logs
render logs --service voip-flask-web
render logs --service voip-agi-bridge

# Check service status
render status --service voip-flask-web
render status --service voip-agi-bridge

# Test health endpoints
curl https://voip-flask-web.onrender.com/health
curl https://voip-agi-bridge.onrender.com/health
```

## Security Considerations

1. **Environment Variables:**
   - Use strong SECRET_KEY
   - Secure AMI credentials
   - Use HTTPS for all communications

2. **Network Security:**
   - Restrict AMI access to known IPs
   - Use VPN for Asterisk server access
   - Enable firewall rules

3. **Database Security:**
   - Use strong database passwords
   - Enable SSL connections
   - Regular backups

## Monitoring and Maintenance

1. **Health Checks:**
   - Monitor service health endpoints
   - Set up alerts for service downtime
   - Regular database backups

2. **Logs:**
   - Monitor service logs regularly
   - Set up log aggregation
   - Track error patterns

3. **Updates:**
   - Keep dependencies updated
   - Regular security patches
   - Monitor Render service status

## Cost Optimization

1. **Render Free Tier:**
   - Both services can run on free tier
   - Services sleep after 15 minutes of inactivity
   - Cold start takes ~30 seconds

2. **Database:**
   - Use Render's free PostgreSQL database
   - Monitor usage to avoid limits

3. **Scaling:**
   - Upgrade to paid plans for production use
   - Consider auto-scaling for high traffic

## Support

For issues with this deployment:

1. Check the troubleshooting section above
2. Review service logs
3. Test individual components
4. Verify network connectivity
5. Check Render service status

## Next Steps

After successful deployment:

1. Set up monitoring and alerts
2. Configure backup strategies
3. Implement security best practices
4. Plan for scaling and optimization
5. Document your specific configuration
