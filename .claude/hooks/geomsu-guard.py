# 검수 직원 전용 안전장치 (클라우드/Linux/Mac/Windows 공용, python3 필요)
# - Edit/Write: 검수 결과 파일과 검수 직원 메모리 폴더만 허용
# - Bash/PowerShell: 파일을 바꾸는 흔한 명령 차단 (완벽하지 않음)
import json
import re
import sys


def block(msg):
    sys.stderr.write(msg + "\n")
    sys.exit(2)


try:
    data = json.loads(sys.stdin.buffer.read().decode("utf-8"))
except Exception:
    block("차단: 훅 입력을 읽을 수 없음")

tool = str(data.get("tool_name") or "")
inp = data.get("tool_input") or {}

if tool in ("Edit", "Write", "NotebookEdit"):
    path = str(inp.get("file_path") or inp.get("notebook_path") or "").replace("\\", "/")
    if path.endswith("/docs/검수-결과.md") or path == "docs/검수-결과.md":
        sys.exit(0)
    if "/.claude/agent-memory/검수/" in path or path.startswith(".claude/agent-memory/검수/"):
        sys.exit(0)
    block("차단: 검수 직원은 코드를 고칠 수 없습니다. 고칠 내용은 docs/검수-결과.md에 적어 개발 직원에게 넘기세요. (대상: %s)" % path)

if tool in ("Bash", "PowerShell"):
    cmd = str(inp.get("command") or "")
    clean = re.sub(r"[0-9]?>&[0-9]", "", cmd)
    clean = re.sub(r"[0-9]?>{1,2}\s*(/dev/null|\$null|nul)\b", "", clean)
    if ">" in clean:
        block("차단: 검수 직원은 명령으로 파일에 쓸 수 없습니다.")
    bad = (
        r"(^|[;&|(` ])(rm|mv|cp|tee|truncate|touch|mkdir|chmod|ln|patch|del|erase|ren|rename|copy|move|md|rd|rmdir)( |$)"
        r"|sed +(-[a-zA-Z]*i|--in-place)|perl +-[a-zA-Z]*i"
        r"|(Remove|Move|Copy|Rename|New|Set|Clear)-Item|(Set|Add)-Content|Out-File|Tee-Object"
        r"|git +(commit|push|add|apply|checkout|restore|reset|stash|merge|rebase)"
        r"|(npm|pnpm|yarn|pip|pip3|winget|choco|scoop|apt|apt-get|brew) +(install|add|i)( |$)"
    )
    if re.search(bad, cmd):
        block("차단: 검수 직원은 파일을 바꾸거나 설치하는 명령을 실행할 수 없습니다.")

sys.exit(0)
