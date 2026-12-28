#!/bin/bash
# Fetch only the CC0 VRoid sample models (pixiv VRoid Project; per-model licences in CREDITS.md of the source).
set -e; H=$(cd "$(dirname "$0")" && pwd); mkdir -p "$H/models"; B=https://huggingface.co/datasets/Rose-and-Knight/chimera-vroid-library/resolve/main/archives
for a in 01 02; do (curl -sL $B/sources-$a.tar.gz | tar xzf - -C "$H/models" --strip-components=1 --wildcards '*/HairSample_Male/*' '*/Sendagaya_Shino/*' '*/Victoria_Rubin/*' '*/Darkness_Shibu/*' '*/Sakurada_Fumiriya/*' || true) & done; wait; ls "$H/models"
