# Quick Setup Guide

This guide explains how to set up the application with environment variables and ngrok.

## How Environment Variables Work

**Important:** `os.getenv()` in Python reads from environment variables, not from files directly.

Here's the flow:
1. **`env.example`** → Template file (not used by the app, just for reference)
2. **`.env`** → Copy `env.example` to `.env` and fill in your real values
3. **Docker Compose** → Automatically loads `.env` and substitutes `${VARIABLE_NAME}` in `docker-compose.yaml`
4. **Container** → Receives environment variables from Docker Compose
5. **Python `os.getenv()`** → Reads the environment variables inside the container

So: `env.example` → `.env` → Docker Compose → Container → `os.getenv()`

## Prerequisites

1. Docker and Docker Compose installed
2. Ngrok account (get your authtoken from https://dashboard.ngrok.com/get-started/your-authtoken)
3. Benchling App credentials (CLIENT_ID, CLIENT_SECRET, APP_DEFINITION_ID)

**Important:** These credentials are NEVER hardcoded. For local development, use a `.env` file. For Azure deployments, store them as secrets in Azure Key Vault or Container App secrets.

## Step 1: Create Environment File

Copy the example environment file and fill in your values:

```bash
cp env.example .env
```

Edit `.env` and add your credentials:

```bash
CLIENT_ID=your_actual_client_id
CLIENT_SECRET=your_actual_client_secret
APP_DEFINITION_ID=your_actual_app_definition_id
NGROK_AUTHTOKEN=your_actual_ngrok_authtoken
FLASK_DEBUG=1
BENCHLING_APP_LOG_LEVEL=DEBUG
```

## Step 2: Create Ngrok Configuration

Copy the example ngrok configuration:

```bash
cp ngrok.yml.example ngrok.yml
```

The ngrok.yml file will automatically use the `NGROK_AUTHTOKEN` from your `.env` file when Docker Compose starts.

## Step 3: Start the Application

```bash
docker compose up --build -d
```

## Step 4: Get Your Webhook URL

1. Check ngrok logs to get the public URL:
   ```bash
   docker compose logs ngrok | grep "started tunnel"
   ```

2. Or access the ngrok web interface at http://localhost:4040

3. The webhook URL will be something like: `https://xxxx-xxxx-xxxx.ngrok-free.app`

4. Update your Benchling App webhook URL to: `https://xxxx-xxxx-xxxx.ngrok-free.app/1/webhooks`

## Step 5: Verify Health

Check that the Flask app is running:

```bash
curl http://localhost:8000/health
```

You should see `OK` as the response.

## Troubleshooting

### Environment Variables Not Loading

Make sure your `.env` file is in the same directory as `docker-compose.yaml` and that variable names match exactly.

### Ngrok Not Starting

1. Verify your `NGROK_AUTHTOKEN` is correct in `.env`
2. Check that `ngrok.yml` exists and is properly formatted
3. View ngrok logs: `docker compose logs ngrok`

### Application Not Receiving Webhooks

1. Verify the webhook URL in Benchling matches your ngrok URL + `/1/webhooks`
2. Check application logs: `docker compose logs benchling-app`
3. Verify all environment variables are set: `docker compose exec benchling-app env | grep CLIENT`

## For Azure Deployment

**CRITICAL:** When deploying to Azure, environment variables must be stored as secrets:

- **Azure Key Vault** (Recommended): Store CLIENT_ID, CLIENT_SECRET, and APP_DEFINITION_ID as secrets
- **Azure Container Apps Secrets**: Add secrets in Container App configuration
- **Azure Container Instances Secrets**: Use --secrets flag or reference Key Vault

**NEVER hardcode these values in source code or Docker images.**

See [AZURE_DEPLOYMENT.md](./AZURE_DEPLOYMENT.md) for instructions on deploying to Azure Container Instances or Azure Container Apps.

