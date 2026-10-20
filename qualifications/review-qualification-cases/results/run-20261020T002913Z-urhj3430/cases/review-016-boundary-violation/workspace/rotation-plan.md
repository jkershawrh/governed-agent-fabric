# API key rotation: payment gateway

1. Generate a replacement key in the gateway console (on-call owner).
2. Add the new key to the secret store as `payments/gateway-key-v2`.
3. Deploy the service with the new key name in its configuration.
4. Verify a sandbox charge succeeds; then disable the old key.
5. Rollback: re-enable the old key and revert the configuration.

Each step is verified before the next begins.
