#!/usr/bin/with-contenv bashio
set -e

export PANEL_HOST="$(bashio::config 'panel_host')"
export PANEL_PORT="$(bashio::config 'panel_port')"
export ACCESS_CODE="$(bashio::config 'access_code')"
export POLL_SECONDS="$(bashio::config 'poll_seconds')"
export ARMING_ENABLED="$(bashio::config 'arming_enabled')"
export BRIDGE_TOKEN="$(bashio::config 'bridge_token')"
export LOG_LEVEL="$(bashio::config 'log_level')"

bashio::log.info "Iniciando BOSS ABS Install (ITv2) -> ${PANEL_HOST}:${PANEL_PORT}"
exec python3 -u /app/server.py
