# Google Cloud Deployment Information

## VM Information

NAME: senior-forum-vm
ZONE: us-east1-b
MACHINE_TYPE: e2-medium
PREEMPTIBLE: 
INTERNAL_IP: 10.142.0.2
EXTERNAL_IP: 34.139.188.164

- Installed curl, git, python3 and docker

## Firewall
- Ports 80 and 443 are opened for tcp connections for http and https 
- View firewall rules with `gcloud compute firewall-rules list` in cloud shell editor

## Backups
- Backups are stored in misago_docker/backups 
- Backups are ran automatically daily but can be ran manually using `./appctl backup`
- Backups will also be stored on a seperate private storage bucket in google cloud
- store to this bucker using `gcloud storage rsync backups/ gs://your-bucket-name/misago-backups/`
	- rsync only pushes new files 
- We can automate this using a shell script and cron tasks
