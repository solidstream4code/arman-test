# Kubernetes manifests

```
kubernetes/
├── kind-config.yaml        local 3-node kind cluster ("arman")
├── base/                   the app, the same in every environment
└── overlays/
    └── local/              the kind cluster: pins the image tags
```

- Preview the final YAML: `make render`
- See what would change in the cluster: `make diff`
- Release the current commit: `make apply` (or `make deploy` to also build images)
- Validate like CI does: `make ci-manifests`

Secrets are never in this folder: `make secrets` creates them from `kubernetes/.env` (git-ignored).
