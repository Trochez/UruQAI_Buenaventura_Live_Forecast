# Pages deployment

Enable Settings → Pages → Build and deployment → Source: GitHub Actions. The pinned workflow publishes only frontend/dist; read-only build, pages:write/id-token:write isolated in deploy job. Manual dispatch, daily 04:15 UTC, or main code change. Capture-triggered deployment and rollback remain pending. No paid service or GO claim.