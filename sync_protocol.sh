#!/bin/sh
# Copy the protocol package from the submodule into the integration: HACS downloads don't include submodules.
# Run after bumping protocol/, and commit the result.
set -e
cd "$(dirname "$0")"
dst=custom_components/hummingbird/hummingbird_protocol
rm -rf "$dst"
mkdir -p "$dst"
cp protocol/python/hummingbird_protocol/*.py "$dst/"
echo "synced protocol $(git -C protocol rev-parse --short HEAD) -> $dst"
