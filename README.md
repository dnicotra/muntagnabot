# MuntagnaBot

A Telegram bot for monitoring and alerting.

## Requirements

- Python 3.13+
- uv (for dependency management)

## Running Locally

1. Install dependencies:
```bash
uv sync
```

2. Set up environment variables:
```bash
# Copy the template file
cp .env.template .env

# Edit .env with your actual values
# BOT_TOKEN=your_actual_bot_token_from_botfather
# CHANNEL_ID=@your_channel_or_numeric_id
```

3. Run the bot:
```bash
uv run main.py
```

## Docker Usage

### Building and Running with Docker

1. Build the Docker image:
```bash
docker build -t muntagnabot .
```

2. Run the container:
```bash
docker run -d --name muntagnabot --env-file .env -v $(pwd)/data:/app/data -v $(pwd)/output:/app/output muntagnabot
```

### Using Docker Compose (Recommended)

1. Set up environment variables:
```bash
# Copy the template file
cp .env.template .env

# Edit .env with your actual values
nano .env  # or use your preferred editor
```

2. Start the service:
```bash
docker-compose up -d
```

3. View logs:
```bash
docker-compose logs -f
```

4. Stop the service:
```bash
docker-compose down
```

### Raspberry Pi Setup

This project is optimized to run on Raspberry Pi devices. The Docker configuration supports ARM64 and ARMv7 architectures.

#### Prerequisites for Raspberry Pi:
1. **Install Docker** on your Raspberry Pi:
```bash
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
```

2. **Install Docker Compose**:
```bash
sudo apt-get update
sudo apt-get install -y docker-compose
```

3. **Reboot** your Raspberry Pi after installation.

#### Running on Raspberry Pi:
The build process may take longer on Raspberry Pi due to compiling native dependencies. Be patient during the first build.

```bash
# Clone your project to the Raspberry Pi
git clone <your-repo-url>
cd MuntagnaBot

# Set up environment variables
cp .env.template .env
nano .env  # Edit with your actual bot token and channel ID

# Start the service
docker-compose up -d

# Monitor the build progress and logs
docker-compose logs -f
```

#### Performance Notes:
- The container is configured with a 512MB memory limit suitable for Raspberry Pi
- Build times will be longer on ARM devices due to native compilation
- Consider using a pre-built image from a registry for faster deployment

### Environment Variables

- `BOT_TOKEN`: Your Telegram bot token from BotFather
- `CHANNEL_ID`: Target channel ID (e.g., `@your_channel` or numeric ID like `-1001234567890`)

## Security

**Important**: Never commit your `.env` file to version control as it contains sensitive tokens.

- The `.env` file is already included in `.gitignore`
- Use `.env.template` as a reference for required environment variables
- Always copy `.env.template` to `.env` and fill in your actual values locally
- Consider using environment variables or secrets management in production

## Data Persistence

The Docker setup mounts the `data/` and `output/` directories to persist data between container restarts.