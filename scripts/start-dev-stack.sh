#!/bin/bash
set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
WHITE='\033[1;37m'
NC='\033[0m' # No Color

# ASCII Art
print_banner() {
    echo -e "${CYAN}"
    cat << "EOF"
    ╔═══════════════════════════════════════════════════════════════╗
    ║                                                               ║
    ║   ┌─┐┌─┐┬─┐┌─┐┌─┐┬─┐  ┬  ┌─┐┌┬┐┌┬┐┌─┐┬─┐                   ║
    ║   │  ├─┤├┬┘├┤ ├┤ ├┬┘  │  ├─┤ ││ ││├┤ ├┬┘                   ║
    ║   └─┘┴ ┴┴└─└─┘└─┘┴└─  ┴─┘┴ ┴─┴┘─┴┘└─┘┴└─                   ║
    ║                                                               ║
    ║          🎮 Temporal Workflow Guessing Game 🎮                ║
    ║                                                               ║
    ╚═══════════════════════════════════════════════════════════════╝
EOF
    echo -e "${NC}"
}

# Spinner function
spinner() {
    local pid=$1
    local delay=0.1
    local spinstr='⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏'
    while [ "$(ps a | awk '{print $1}' | grep $pid)" ]; do
        local temp=${spinstr#?}
        printf " [%c]  " "$spinstr"
        local spinstr=$temp${spinstr%"$temp"}
        sleep $delay
        printf "\b\b\b\b\b\b"
    done
    printf "    \b\b\b\b"
}

# Check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Clear screen and show banner
clear
print_banner

echo -e "${WHITE}Starting Career Ladder Development Stack...${NC}\n"

# Check prerequisites
echo -e "${YELLOW}📋 Checking prerequisites...${NC}"

if ! command_exists docker; then
    echo -e "${RED}❌ Docker not found! Please install Docker first.${NC}"
    exit 1
fi

if ! command_exists uv; then
    echo -e "${RED}❌ uv not found! Install with: curl -LsSf https://astral.sh/uv/install.sh | sh${NC}"
    exit 1
fi

echo -e "${GREEN}✅ All prerequisites met!${NC}\n"

# Check if .env exists
if [ ! -f .env ]; then
    echo -e "${YELLOW}📝 Creating .env file from template...${NC}"
    cp .env.example .env
    echo -e "${GREEN}✅ .env file created! Add your GEMINI_API_KEY for full experience.${NC}\n"
fi

# Install dependencies
echo -e "${BLUE}📦 Installing dependencies...${NC}"
uv sync --all-extras &
spinner $!
echo -e "${GREEN}✅ Dependencies installed!${NC}\n"

# Start Temporal
echo -e "${PURPLE}🚀 Starting Temporal services...${NC}"
docker-compose up -d &
spinner $!

# Wait for PostgreSQL to be ready
echo -e "${YELLOW}⏳ Waiting for PostgreSQL to be ready...${NC}"
max_attempts=30
attempt=0
while ! docker-compose exec -T postgres pg_isready -U temporal > /dev/null 2>&1; do
    if [ $attempt -eq $max_attempts ]; then
        echo -e "${RED}❌ PostgreSQL failed to start after 30 seconds${NC}"
        exit 1
    fi
    sleep 1
    attempt=$((attempt + 1))
    printf "."
done
echo -e "\n${GREEN}✅ PostgreSQL is ready!${NC}"

# Wait for Temporal to be ready
echo -e "${YELLOW}⏳ Waiting for Temporal to be ready...${NC}"
attempt=0
while ! curl -s http://localhost:8080 > /dev/null 2>&1; do
    if [ $attempt -eq $max_attempts ]; then
        echo -e "${RED}❌ Temporal failed to start after 30 seconds${NC}"
        exit 1
    fi
    sleep 1
    attempt=$((attempt + 1))
    printf "."
done
echo -e "\n${GREEN}✅ Temporal is ready!${NC}\n"

# Display status
echo -e "${CYAN}╔═══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${CYAN}║                    🎉 Stack is Ready! 🎉                      ║${NC}"
echo -e "${CYAN}╚═══════════════════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "${WHITE}📍 Service URLs:${NC}"
echo -e "   ${BLUE}Temporal UI:${NC} http://localhost:8080"
echo -e "   ${BLUE}Temporal gRPC:${NC} localhost:7233"
echo ""
echo -e "${WHITE}🎮 To start playing:${NC}"
echo ""
echo -e "   ${YELLOW}1. Start the worker (Terminal 1):${NC}"
echo -e "      ${GREEN}LOG_FORMAT=console uv run python -m career_ladder.worker${NC}"
echo ""
echo -e "   ${YELLOW}2. Play the game (Terminal 2):${NC}"
echo -e "      ${GREEN}LOG_FORMAT=console uv run python -m career_ladder.client${NC}"
echo ""
echo -e "${WHITE}🛠️  Development commands:${NC}"
echo -e "   ${BLUE}Run tests:${NC} uv run pytest -n auto"
echo -e "   ${BLUE}Format code:${NC} uv run ruff format"
echo -e "   ${BLUE}Lint:${NC} uv run ruff check --fix"
echo -e "   ${BLUE}Type check:${NC} uv run mypy src"
echo ""
echo -e "${WHITE}🛑 To stop everything:${NC}"
echo -e "   ${RED}docker-compose down${NC}"
echo ""
echo -e "${PURPLE}Happy coding! 🚀${NC}"