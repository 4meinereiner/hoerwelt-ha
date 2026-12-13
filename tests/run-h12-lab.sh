#!/usr/bin/env bash
# Disposable local broker. Requires mosquitto, mosquitto-clients, OpenSSL and Docker.
set -euo pipefail
version="${1:?expected a Home Assistant Core series}.0"
lab="$(mktemp -d)"
broker_id=
cleanup() {
  if [[ -n "$broker_id" ]]; then
    docker logs --tail 40 "$broker_id" || true
    docker rm -f "$broker_id" >/dev/null || true
  fi
  rm -f -- "$lab"/{ca.pem,ca.key,ca.srl,other.pem,other.key,server.csr,server.key,server.pem,ext,passwd,acl,broker.conf,broker.log}
  rmdir -- "$lab"
}
trap cleanup EXIT
export HW_LAB_PORT=18883
export HW_LAB_HA="$(openssl rand -hex 18)" HW_LAB_A="$(openssl rand -hex 18)" HW_LAB_B="$(openssl rand -hex 18)"
a=freekiosk/hoerwelt-0123456789abcdef_hw03
b=freekiosk/hoerwelt-1123456789abcdef_hw03
openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj /CN=Hoerwelt-fixture -keyout "$lab/ca.key" -out "$lab/ca.pem" 2>/dev/null
openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj /CN=Untrusted-fixture -keyout "$lab/other.key" -out "$lab/other.pem" 2>/dev/null
openssl req -new -newkey rsa:2048 -nodes -subj /CN=127.0.0.1 -keyout "$lab/server.key" -out "$lab/server.csr" 2>/dev/null
printf 'subjectAltName=IP:127.0.0.1\nextendedKeyUsage=serverAuth\n' > "$lab/ext"
openssl x509 -req -days 2 -in "$lab/server.csr" -CA "$lab/ca.pem" -CAkey "$lab/ca.key" -CAcreateserial -extfile "$lab/ext" -out "$lab/server.pem"
mosquitto_passwd -b -c "$lab/passwd" ha "$HW_LAB_HA"
mosquitto_passwd -b "$lab/passwd" player_a "$HW_LAB_A"
mosquitto_passwd -b "$lab/passwd" player_b "$HW_LAB_B"
{
  for pair in "player_a $a" "player_b $b"; do
    read -r user prefix <<< "$pair"
    id="${prefix##*hoerwelt-}"
    printf 'user %s\n' "$user"
    printf 'topic write homeassistant/+/freekiosk_%s/+/config\n' "$id"
    for suffix in availability state media/# family/teams/state policy_result announcement/status audio_result; do
      printf 'topic write %s/%s\n' "$prefix" "$suffix"
    done
    printf 'topic read %s/set/#\n' "$prefix"
  done
  printf 'user ha\n'
  for prefix in "$a" "$b"; do
    id="${prefix##*hoerwelt-}"
    printf 'topic read homeassistant/+/freekiosk_%s/+/config\n' "$id"
    for suffix in availability state media/# family/teams/state policy_result announcement/status audio_result; do
      printf 'topic read %s/%s\n' "$prefix" "$suffix"
    done
    for command in policy announcement/speak announcement/stop app/+/open brightness volume player audio_play audio_stop; do
      printf 'topic write %s/set/%s\n' "$prefix" "$command"
    done
  done
} > "$lab/acl"
cat > "$lab/broker.conf" <<EOF
listener $HW_LAB_PORT 127.0.0.1
allow_anonymous false
password_file $lab/passwd
acl_file $lab/acl
cafile $lab/ca.pem
certfile $lab/server.pem
keyfile $lab/server.key
tls_version tlsv1.2
persistence false
log_type error
log_type warning
EOF
broker_id="$(docker run --detach --network host --user "$(id -u):$(id -g)" \
  --mount "type=bind,src=$lab,dst=$lab,readonly" \
  --entrypoint /usr/sbin/mosquitto eclipse-mosquitto:2.0.22 -c "$lab/broker.conf")"
tls=(-p "$HW_LAB_PORT" -V mqttv5 -q 1)
for attempt in {1..30}; do
  if mosquitto_pub "${tls[@]}" -h 127.0.0.1 --cafile "$lab/ca.pem" -u player_a -P "$HW_LAB_A" -t "$a/availability" -m online -r 2>/dev/null; then
    break
  fi
  [[ "$(docker inspect --format "{{.State.Running}}" "$broker_id")" == true ]]
  [[ "$attempt" -lt 30 ]]
  sleep 0.2
done
deny_connection() {
  if mosquitto_pub "${tls[@]}" "$@" -t "$a/availability" -m probe >/dev/null 2>&1; then
    echo "FAIL: a connection with invalid credentials or certificate succeeded"
    exit 1
  fi
}
deny_connection -h 127.0.0.1 --cafile "$lab/other.pem" -u player_a -P "$HW_LAB_A"
deny_connection -h localhost --cafile "$lab/ca.pem" -u player_a -P "$HW_LAB_A"
deny_connection -h 127.0.0.1 --cafile "$lab/ca.pem" -u player_a -P wrong
deny_connection -h 127.0.0.1 --cafile "$lab/ca.pem"
echo "PASS TLS: trusted CA and IP; rejected unrelated CA, host mismatch, wrong password and anonymous access"

docker run --rm --network host --entrypoint python3 \
  --env HW_LAB_PORT --env HW_LAB_HA --env HW_LAB_A --env HW_LAB_B --env HW_LAB_SOAK_SECONDS \
  --mount "type=bind,src=$PWD,dst=/project,readonly" \
  --mount "type=bind,src=$lab/ca.pem,dst=/fixture-ca.pem,readonly" \
  "ghcr.io/home-assistant/home-assistant:$version" /project/tests/h12_lab.py

if [[ $# -ge 2 ]]; then
  intermediate=()
  if [[ $# -ge 3 ]]; then
    intermediate=(--mount "type=bind,src=$3/custom_components/hoerwelt,dst=/intermediate,readonly")
  fi
  docker run --rm --network host --entrypoint python3 \
    --env HW_LAB_PORT --env HW_LAB_HA --env HW_LAB_A --env HW_LAB_B \
    --mount "type=bind,src=$PWD,dst=/project,readonly" \
    --mount "type=bind,src=$2/custom_components/hoerwelt,dst=/baseline,readonly" \
    "${intermediate[@]}" \
    --mount "type=bind,src=$lab/ca.pem,dst=/fixture-ca.pem,readonly" \
    "ghcr.io/home-assistant/home-assistant:$version" /project/tests/h13_upgrade.py
fi
