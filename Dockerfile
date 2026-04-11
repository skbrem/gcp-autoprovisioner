FROM python:3.11-slim

# 1. Install only the essentials (added unzip, removed software-properties-common)
RUN apt-get update && apt-get install -y \
    curl \
    unzip \
    gnupg \
    && rm -rf /var/lib/apt/lists/*

# 2. Install OpenTofu
RUN curl -LO https://github.com/opentofu/opentofu/releases/download/v1.6.0/tofu_1.6.0_linux_amd64.zip \
    && unzip tofu_1.6.0_linux_amd64.zip -d /usr/local/bin/ \
    && rm tofu_1.6.0_linux_amd64.zip

# 3. Rest of your app setup...
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

CMD exec gunicorn --bind :$PORT --workers 1 --threads 8 --timeout 0 app:app
