#!/usr/bin/with-contenv bashio
cd /opt/cra || exit 1
exec python3 -u -B -m app
