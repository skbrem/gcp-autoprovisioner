# Use a lightweight Python image
FROM python:3.9-slim

# 1. Install Terraform
RUN apt-get update && apt-get install -y gnupg software-properties-common curl
RUN curl -fsSL https://apt.releases.hashicorp.com/gpg | apt-key add -
RUN apt-add-repository "deb [arch=amd64] https://apt.releases.hashicorp.com $(lsb_release -cs) main"
RUN apt-get update && apt-get install terraform

# 2. Copy your website and Terraform files
WORKDIR /app
COPY . /app

# 3. Install web server requirements
RUN pip install Flask

# 4. Start the "Listener"
CMD ["python", "app.py"]
