"""Constants for the Bentel Absoluta integration."""

from __future__ import annotations

DOMAIN = "bentel_absoluta"

# ---- Config entry data keys ----
CONF_NAME = "name"
CONF_SERIAL = "serial"
CONF_PIN = "pin"
CONF_CLIENT_ID = "client_id"

# With a host in the entry, the panel is reached through the home network.
DEFAULT_LOCAL_PORT = 3064

# ---- Bridge mode: read the panel through the BOSS ABS Install add-on ----
# With a bridge token in the entry, the integration does NOT open its own ITv2
# session (which the panel allows only one of): it reads the state and sends
# commands through the add-on's REST bridge, so the add-on, this integration
# and the CRA receptora can all run at the same time.
CONF_BRIDGE_TOKEN = "bridge_token"
CONF_BRIDGE_URL = "bridge_url"  # optional; empty means auto-discover the add-on
DEFAULT_BRIDGE_PORT = 8099
BRIDGE_ADDON_SUFFIX = "boss_abs_install"
# The bridge is a cheap local poll (the add-on holds the live session), so it
# can be polled often without ever contending for the panel's connection.
DEFAULT_BRIDGE_INTERVAL = 5  # seconds

# Optional Home Assistant code, unrelated to the panel PIN.
CONF_CODE = "code"
CONF_CODE_ARM = "code_arm_required"

# ---- Options keys / defaults ----
# Tier 1 has no session-contention risk so no floor is enforced; Tier 2
# opens a real session on the panel, so a floor protects against
# configuring away the "don't fight the real app for the session"
# tradeoff the whole design is built around.
CONF_SYNC_INTERVAL = "sync_interval"
CONF_SNAPSHOT_INTERVAL = "snapshot_interval"
DEFAULT_SYNC_INTERVAL = 30  # seconds
DEFAULT_SNAPSHOT_INTERVAL = 600  # seconds (10 minutes)
MIN_SNAPSHOT_INTERVAL = 120  # seconds (2 minutes) - enforced floor

# ---- Recording cameras when a zone goes into alarm (0.6.0) ----
# The whole recording configuration lives under this single options key, as
# a dict, so the existing options (intervals, code) are never disturbed.
CONF_RECORD = "record"
# An Echo that calls a contact when the alarm goes off.
CONF_ALEXA = "alexa"
ALEXA_ENABLED = "enabled"
ALEXA_ENTITY = "entity_id"
ALEXA_COMMAND = "command"

# ---- Talking to the house (options) ----
CONF_VOICE = "voice"
VOICE_MODE = "mode"
VOICE_NUMBER = "number"
# Keys inside the record dict:
RECORD_ENABLED = "enabled"
RECORD_DURATION = "duration"  # seconds of video to keep after the trigger
RECORD_LOOKBACK = "lookback"  # seconds of video from before the trigger (needs the camera's stream)
RECORD_LOCAL_DIR = "local_dir"
RECORD_KEEP_LOCAL = "keep_local"
RECORD_CAMERAS = "cameras"  # {str(zone_id): "camera.entity"}
RECORD_SMB = "smb"
RECORD_SFTP = "sftp"
RECORD_FTP = "ftp"
RECORD_EMAIL = "email"
DEFAULT_RECORD_DURATION = 15  # seconds
# 0 by default: a camera with no stream prerecord buffer can make camera.record
# fail if asked for seconds from before the trigger. The user can raise it.
DEFAULT_RECORD_LOOKBACK = 0  # seconds
DEFAULT_RECORD_LOCAL_DIR = "/media/bentel-absoluta"
# A transport is only attempted when its own "address" field is filled in.
DEFAULT_SFTP_PORT = 22
DEFAULT_FTP_PORT = 21
DEFAULT_SMTP_PORT = 587

# ---- API constants ----
API_BASE = "https://mobile.absoluta.info"
APP_VERSION = "3.3.0"
APP_NAME = "com.imavis.absolutafree"
# The only value ever observed for this field - unclear if it varies for
# a panel connected via GPRS/3G rather than LAN/Wi-Fi.
PANEL_TYPE = "LAN"

# ---- Timing ----
# Bounded wait for the initial pageReady burst (main/settings/status/
# scenario) after credentials are submitted.
BURST_TIMEOUT = 10  # seconds
# Bounded wait for a command's confirming pageChanged diff. Not receiving
# one within this window is NOT an error - the command already succeeded
# per the API's fire-and-forget contract (see "Command failure semantics").
COMMAND_CONFIRM_TIMEOUT = 5  # seconds
# After the first confirming diff, how long to keep listening for the rest
# (a global arm changes both the main and the status pages).
COMMAND_SETTLE_TIME = 1  # seconds
# Defensive hard ceiling on total session lifetime, independent of the
# per-step timeouts above, so a bug in those can never turn into holding
# the exclusive session lock indefinitely. Real observed session
# lifetimes before an involuntary drop ranged roughly 50s-214s, so these
# ceilings sit comfortably inside that range.
SESSION_CEILING_SNAPSHOT = 30  # seconds
SESSION_CEILING_COMMAND = 15  # seconds
# Config Flow's UNREACHABLE retry - this code can mean either a wrong
# serial or a transiently-unreachable real panel, e.g. right after
# another client's session was evicted.
UNREACHABLE_RETRY_DELAY = 3  # seconds

# Live view: one session kept open so zones change on screen as they happen.
# It takes the panel's only connection, hence the automatic end.
LIVE_DURATION = 600  # seconds
LIVE_RETRY_DELAY = 3  # seconds
LIVE_MAX_FAILURES = 5

# ---- Consecutive-failure thresholds before the coordinator raises
# UpdateFailed ----
TIER1_FAILURE_THRESHOLD = 5
TIER2_FAILURE_THRESHOLD = 3

# ---- partitionArming request enum - a direct 1:1 passthrough into
# status.armingStatus[i] ----
ARMING_DISARM = 0
ARMING_STAY = 1
ARMING_AWAY = 2
ARMING_NO_DELAY = 3

# ---- Status value meanings ----
ZONE_STATUS_OK = 0
ZONE_STATUS_OPEN = 5
ZONE_STATUS_ALARM = 1
ZONE_STATUS_BYPASSED = 4

# ---- Panel-language text markers ----
# `notification/synchronize`'s "armed" eventType (255) doesn't carry a
# numeric sub-mode - only a human-readable `eventTypeText` written in
# whatever language the *panel itself* is configured for (independent of
# Home Assistant's own language/locale), distinguishing a partial/Stay
# arm from a full/Away arm. This is a simple case-insensitive substring
# match against known wordings, not language detection - to add support
# for a panel running in another language, just add its own wording for
# "partial arm" to this tuple; nothing else needs to change. An unmatched
# panel language safely falls back to treating the event as a full/Away
# arm rather than raising, since this is only a best-effort optimistic
# update - the next full status refresh always corrects it either way.
# eventType 3 is "valid code": somebody got in, and that includes every read
# made by this integration. Some panels were thought to use it for a disarm
# too, so it only counts as one when the panel's own text says so.
DISARM_TEXT_MARKERS = ("desarm", "disarm", "disinser", "désarm")

PARTIAL_ARM_TEXT_MARKERS = (
    "parcial",  # Portuguese, e.g. "Armado Parcial"
)
