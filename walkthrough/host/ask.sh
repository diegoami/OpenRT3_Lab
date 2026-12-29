#!/bin/bash
# ask.sh: rt3engine's bot is asked for the orders of the next month. What the adapter cannot do is named.
cd ${RT3ENGINE:?}; [ -f .cache/env.sh ] && . .cache/env.sh
exec target/release/rt3ctl mirror next "$@" --without ${WITHOUT:-double-track,hang-wire,take-down-building,sell-shares,issue-shares,offer-merger,declare-bankruptcy}
