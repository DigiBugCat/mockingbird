# Security policy

## Reporting

Please use GitHub's private vulnerability reporting for security issues. Do
not open a public issue containing credentials, OAuth callbacks, private model
traffic, or exploit details.

If private reporting is unavailable, contact the repository owner through the
GitHub profile and share only enough information to establish a private
channel.

## Supported version

Security fixes target the current `main` branch. Mockingbird intentionally
binds its proxy to loopback, keeps management endpoints disabled, stores local
state with restrictive permissions, and refuses unknown Claude executable
hashes.
