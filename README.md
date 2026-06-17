# MetaAdsAI - Marketing Automation Platform

AI-powered multi-platform marketing automation for Bangladeshi expat businesses in Saudi Arabia and UAE.

## Features

### Phase 1: Core Infrastructure
- ✅ Unified API connectors (Meta, TikTok, WhatsApp)
- ✅ Google Sheets integration
- ✅ Centralized logging system
- ✅ Configuration management

### Phase 2: Social Automation Engine
- Auto-post to Facebook, Instagram, TikTok
- AI-generated captions for Bangladeshi expats
- Scheduled posting (09:00, 15:00, 21:00)

### Phase 3: Landing Page System
- Mobile-first design
- Product catalog with fish marketplace
- Video gallery
- WhatsApp order integration
- Admin panel

### Phase 4: Analytics Dashboard
- Real-time campaign metrics
- Multi-platform spend tracking
- WhatsApp conversation analytics
- Google Sheets sync

### Phase 5: AI Recommendation Engine
- Creative performance analysis
- Audience saturation detection
- Frequency optimization
- Budget recommendations

## Quick Start

```bash
# Clone repository
cd MetaAdsAI

# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env

# Configure credentials
# Edit .env with your API keys

# Run the application
python -m src.main
```

## Project Structure

```
MetaAdsAI/
├── src/
│   ├── ai/                    # AI recommendation engine
│   ├── analyzers/             # Performance analyzers
│   ├── api/                   # API integrations
│   ├── collectors/            # Data collectors
│   ├── cpa_engine/            # CPA optimization
│   ├── creative_lab/           # Content generation
│   ├── dashboards/            # Analytics dashboards
│   ├── landing_page/          # Landing page system
│   ├── social/                # Social media automation
│   ├── utils/                 # Utilities
│   └── mcp/                   # MCP server
├── config/
│   ├── captions/              # Caption templates
│   └── social_media/          # Platform configs
├── data/
│   ├── cache/                 # Cached data
│   ├── processed/             # Processed reports
│   ├── raw/                   # Raw data from APIs
│   └── reports/               # Generated reports
├── assets/
│   ├── images/                # Content images
│   ├── videos/                # Content videos
│   └── social/                # Social media assets
├── logs/                      # Application logs
├── scripts/                   # Utility scripts
└── tests/                     # Unit tests
```

## Configuration

Edit `.env` with your API credentials:

1. **Meta Marketing API**: Get credentials from Meta Business Suite
2. **TikTok Marketing API**: Get credentials from TikTok Ads Manager
3. **WhatsApp Business API**: Get credentials from Meta Business Suite
4. **Google Sheets**: Create service account and share spreadsheet

## Supported Platforms

| Platform | Status | Features |
|----------|--------|----------|
| Meta (Facebook/Instagram) | ✅ Ready | Ads, Posts, Stories, Analytics |
| TikTok | ✅ Ready | Ads, Videos, Analytics |
| WhatsApp | ✅ Ready | Business API, Orders |
| Google Sheets | ✅ Ready | Reporting, Sync |

## Target Audience

Bangladeshi expatriates in:
- 🇸🇦 Saudi Arabia
- 🇦🇪 United Arab Emirates (UAE)

## License

MIT License
