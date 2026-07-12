#!/bin/sh
set -eu

umask 077
exec /CLIProxyAPI/CLIProxyAPI "$@"
