# This Investigation includes needed steps for deploying our Misago repo onto google cloud to be accessible via the web. Google cloud uses a VM to run misago using google compute and pulls updates or changes via git from github.

# Pre Setup

- Secure Domain name
- Open google cloud account and enable google compute

---

# 1. Prepare Customizations for Misgo-docker

- Template edits should go in same folder as dev (`theme/templates/misago/`)
- Export themes to be applied on admin panel
- Ensure Misago Versions match
- plugins go in plugin folder
- For edited frontend source css run `npm run build` and put `misago.css` at `theme/static/misago/css/misago.css`

---

# 2. Use google compute engine

- From google cloud shell with correct project selected
- Reserve a static IP

```bash
  gcloud compute addresses create misago-ip --region=us-east1
```

- Create Debian or Ubuntu VM

```bash
  gcloud compute instances create misago-vm \
    --zone=us-east1-b \
    --machine-type=e2-medium \
    --image-family=debian-12 \
    --image-project=debian-cloud \
    --boot-disk-size=30GB \
    --address=misago-ip \
    --tags=http-server,https-server
```

- Open firewall for correct ports

```bash
  gcloud compute firewall-rules create allow-http  --allow=tcp:80  --target-tags=http-server
  gcloud compute firewall-rules create allow-https --allow=tcp:443 --target-tags=https-server
```

- Use the VMs IP to enter into the A record, the domain provider should allow you to edit DNS settings. Enter the IP for the @ record (www is optional) run `nslookup <your-domain.com>` to ensure it is working
- SSH into the VM (Using the google compute dashboard) and install Docker, git, and python

```bash
  sudo apt-get install -y ca-certificates curl git python3
```

- Docker (From dockers official debian install)

```bash
  sudo apt-get update
  sudo install -m 0755 -d /etc/apt/keyrings
  sudo curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc
  sudo chmod a+r /etc/apt/keyrings/docker.asc

  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/debian $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
  sudo apt-get update
  sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
```

- Avoiding permission errors

```bash
  sudo usermod -aG docker $USER
  newgrp docker
```

---

# 3. Setup Misago repo

- clone the repo where misago-docker is installed into the VM
- Add customizations
- Run setup

```bash
  ./appctl setup
```

- Setup will ask for domain, timezone, first admin account
- Collect Static files

```bash
  ./appctl collectstatic
```

- Restart

```bash
  ./appctl restart
```

- Finish in admin panel and import themes, re-enter name, logo, branding
- Set up smtp settings
- Enable sentry if desired
- Disable THP to speed up redis
- Enable fail2ban for 10-min ban after 3 failed sign on attempts
- setup backups

---

# To pull changes use `git pull` within the VM
