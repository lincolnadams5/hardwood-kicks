# Hardwood Kicks: Serverless Basketball Shoe Catalog

IS 531 Serverless Project (Lincoln Adams). One page lists a single store's basketball shoes, read live from DynamoDB.

```
Browser ──► CloudFront ──► S3 (private, OAC)          index.html, config.js, images/*.svg
   └──────► API Gateway (HTTP API) ──► Lambda (Python) ──► DynamoDB Query (pk = STORE#<id>)
```

- `?store=provo`, `?store=slc`, `?store=stgeorge`
- API: `GET /stores`, `GET /items?store=<id>`

## Layout
| Path | What |
|---|---|
| `template.yaml` | SAM/CloudFormation: every AWS resource |
| `src/api/app.py` | Lambda (Python 3.12) |
| `frontend/` | Page + shoe images, synced to S3 |
| `data/items.json` | Stores and items; `scripts/seed.py` loads them |
| `.github/workflows/deploy.yml` | CI/CD: build, deploy, sync, seed, invalidate |
| `bootstrap/github-oidc.yaml` | One-time IAM role that GitHub Actions assumes via OIDC |

## Data model
`pk = STORE#<storeId>`, `sk = SHOE#<slug>`, so one Query returns one store. The store directory lives at `pk = STORES`.

## Deploy
1. Deploy `bootstrap/github-oidc.yaml` once in CloudFormation and copy the `RoleArn` output.
2. Add the repo secret `AWS_ROLE_ARN`.
3. Push to `main`. The Actions run summary shows the live URL.
