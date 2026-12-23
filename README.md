# AWS CSV Upload Pipeline

Upload a CSV file to S3 and have AWS Glue catalog it as a table automatically. It runs on LocalStack or real AWS.

## How it works

```
upload.py → S3 → SQS → Lambda → Glue crawler → Data Catalog
```

1. `main.py upload` uploads the file to `data/<table>/<table>.csv`.
2. S3 sends an event to an SQS queue.
3. The Lambda points the crawler at every folder under `data/` and starts it.
4. The crawler creates or updates one table per folder in the Glue database.

If the crawler is busy, the Lambda fails and SQS retries later (for up to a day).

## Project layout

```
├── main.py                     # all commands
├── docker-compose.yml          # LocalStack
├── .env / .envrc               # environment variables
├── pyproject.toml / uv.lock
├── scripts/                    # upload and reset
├── utils/                      # CSV and S3 helpers
├── lambda/lambda_function.py
├── infra/main.tf               # all AWS resources
└── data/                       # sample CSVs
```

## Prerequisites

- Docker with Compose, Terraform, uv and direnv
- A LocalStack auth token on a plan that includes Glue (the Student plan does)

```bash
sudo pacman -S --needed docker docker-compose terraform uv direnv
sudo systemctl enable --now docker
uv tool install terraform-local
```

To use Docker without `sudo`, run `sudo usermod -aG docker $USER` and log in again. For direnv, add `eval "$(direnv hook zsh)"` to `~/.zshrc`.

## Setup

```bash
cp .env.example .env    # then add your LocalStack token
uv sync
```

## LocalStack

```bash
uv run main.py up                 # start LocalStack and deploy
uv run main.py upload data/       # a file or folder; default is the current one
uv run main.py status             # tables and columns
uv run main.py down               # pause
uv run main.py reset              # delete local state, .venv and .env
```

## Real AWS

Real resources can cost money. You need Terraform 1.4 or later and your own credentials, set up with `aws configure` or `AWS_PROFILE`. No LocalStack token or Docker is needed.

```bash
uv run main.py up --aws
uv run main.py upload data/ --aws
uv run main.py status --aws
uv run main.py down --aws         # destroys everything, including uploaded files
```

Resources are named `csv-pipeline-<account-id>`. The region comes from `AWS_DEFAULT_REGION`, or `ap-south-1`. State is kept in `infra/terraform.tfstate.d/aws/`, so don't delete it while resources exist.

The CSV needs a header row and comma delimiters. Uploading with the same table name replaces the earlier file. Allow a minute or two for the crawler.

## Troubleshooting

| Problem                               | Fix                                                   |
| ------------------------------------- | ----------------------------------------------------- |
| `NoSuchBucket`                        | Run `up` again with the same flags.                   |
| First `up --aws` fails on an IAM role | Wait a minute and run it again.                       |
| No table on LocalStack                | Check `docker compose logs localstack`.               |
| No table on AWS                       | Check the Lambda and Glue crawler logs in CloudWatch. |

## For localstack, to check if the script did its job

```bash
# files in S3
uvx --from awscli aws s3 ls s3://csv-pipeline-data/data/ --recursive

# tables
uvx --from awscli aws glue get-tables \
--database-name csv_pipeline_db --query 'TableList[].Name'

# columns
uvx --from awscli aws glue get-table \
--database-name csv_pipeline_db --name students \
--query 'Table.StorageDescriptor.Columns'
```
