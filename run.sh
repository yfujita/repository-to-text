#!/bin/bash

usage() {
    echo "Usage: $0 <path-to-repo> [ignore-dir ...] [-o output-file] [-s split-size]" >&2
    exit 1
}

OUTPUT=""
SPLIT_SIZE=""
ARGS=()
while [ "$#" -gt 0 ]; do
    case "$1" in
        -o|--output)     [ -n "$2" ] || usage; OUTPUT=$2; shift 2 ;;
        -s|--split-size) [ -n "$2" ] || usage; SPLIT_SIZE=$2; shift 2 ;;
        -*)              usage ;;
        *)               ARGS+=("$1"); shift ;;
    esac
done
set -- "${ARGS[@]}"

REPO_PATH=$1
[ -n "$REPO_PATH" ] || usage
shift

if [ -n "$SPLIT_SIZE" ] && [ -z "$OUTPUT" ]; then
    echo "--split-size requires --output" >&2
    usage
fi

IGNORE_DIRS=""
if [ "$#" -gt 0 ]; then
    IGNORE_DIRS=$(IFS=,; echo "$*")
fi

DOCKER_ARGS=(--rm -v "$REPO_PATH":/repo:ro -e IGNORE_DIRS="$IGNORE_DIRS")
if [ -n "$OUTPUT" ]; then
    mkdir -p "$(dirname "$OUTPUT")" || exit 1
    OUTPUT_DIR=$(cd "$(dirname "$OUTPUT")" && pwd) || exit 1
    # 出力先をマウントし、ホスト側のユーザー権限で書き込む
    DOCKER_ARGS+=(-v "$OUTPUT_DIR":/output --user "$(id -u):$(id -g)"
                  -e OUTPUT_PATH="/output/$(basename "$OUTPUT")" -e SPLIT_SIZE="$SPLIT_SIZE")
    # --user では補助グループが引き継がれないため、明示的に追加する
    for gid in $(id -G); do
        DOCKER_ARGS+=(--group-add "$gid")
    done
fi

docker build -t repository-to-text:latest "$(dirname "$0")" || exit 1
docker run "${DOCKER_ARGS[@]}" repository-to-text:latest
