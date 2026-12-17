#!/usr/bin/env sh
# =====================================================================
#  Chay Dashboard XLDV-Fiber tren may chu noi bo (Linux, khong can internet)
#  - Co Node.js >= 20 (cai san, hoac giai nen vao may-chu-noi-bo/node/): day du chuc nang.
#  - Khong co Node.js: dung may chu tinh bang Python 3 (chi xem trang va du lieu).
#  Huong dan: HUONG_DAN_MAY_CHU_NOI_BO.md
# =====================================================================
cd "$(dirname "$0")" || exit 1
if [ -x may-chu-noi-bo/node/bin/node ]; then exec may-chu-noi-bo/node/bin/node may-chu-noi-bo/server.js "$@"; fi
if command -v node >/dev/null 2>&1; then exec node may-chu-noi-bo/server.js "$@"; fi
echo "Khong thay Node.js: chay may chu tinh bang Python 3 (chi xem trang, khong co Quan tri)."
exec python3 may-chu-noi-bo/may-chu-tinh.py "$@"
