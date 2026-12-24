#!/bin/bash
# below-normal priority runner
powershell -NoProfile -Command "\$p=Start-Process -FilePath '$(cygpath -w "$VIPLA_PY")' -ArgumentList '$*' -NoNewWindow -PassThru; \$p.PriorityClass='BelowNormal'; \$p.WaitForExit()"
