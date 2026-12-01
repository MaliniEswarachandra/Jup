# Use an official Python runtime as a base image
FROM python:3.11-slim

# Set the working directory inside the container
WORKDIR /app

# Copy project files into the container
COPY . /app

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# ...

ADD --chmod=775 "https://pages.github.pie.apple.com/crypto-services/trust-apple-corp-root-cas/trust_apple_corp_root_cas.sh" "/usr/local/bin"
RUN --mount=type=cache,target=/var/lib/apt,sharing=locked \
  apt-get -y update && apt-get install -y --no-install-recommends ca-certificates && \
  bash /usr/local/bin/trust_apple_corp_root_cas.sh && \
  rm /usr/local/bin/trust_apple_corp_root_cas.sh && \
  apt-get remove -y ca-certificates

COPY rsa_key.p8 /app/rsa_key.p8


# Command to run your app
CMD ["python", "main.py"]


