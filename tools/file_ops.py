'''
文件操作工具 -- 读取、写入、追加、列出和删除本地文件。
演示 Agent 与本地文件系统交互的能力。

B 负责完善：
1. 补充 append / list / delete 操作
2. 文件大小限制（读 1MB / 写 500KB）
3. 扩展名白名单（仅允许安全文本格式）
4. 边界条件：空路径、空内容、超大文件
5. 目录遍历防护（os.path.basename + 实数路径校验）
'''

import os
from typing import Any, Dict, List
from .base import Tool


# ---- 安全策略常量 ----
MAX_READ_SIZE = 1 * 1024 * 1024       # 读取上限 1MB
MAX_WRITE_SIZE = 500 * 1024           # 写入上限 500KB
ALLOWED_EXTENSIONS = frozenset({
    '.txt', '.md', '.json', '.csv', '.log',
    '.yaml', '.yml', '.xml', '.html', '.css',
    '.py', '.js', '.ts', '.sh',     # 代码文件（Agent 可能需要读写）
})


class FileOpsTool(Tool):
    '''读取、写入、追加、列出和删除本地文本文件。

    安全措施：
    1. 路径被限制在 workspace/ 目录内（basename + realpath 双重校验）
    2. 写入操作有扩展名白名单
    3. 读写均有大小上限
    4. 空路径 / 空内容等边界条件统一处理
    '''

    @property
    def name(self) -> str:
        return 'file_operation'

    @property
    def description(self) -> str:
        return (
            '操作本地文件。支持五种操作: '
            "'read' 读取文件内容, 'write' 写入内容到文件, "
            "'append' 追加内容到文件末尾, 'list' 列出工作目录中的所有文件, "
            "'delete' 删除文件。"
            '参数: operation 为操作类型, filepath 为文件路径, '
            'content 为写入/追加的内容(仅 write/append 时需要)。'
            "例如: 读取文件 operation='read' filepath='./test.txt'"
        )

    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            'type': 'object',
            'properties': {
                'operation': {
                    'type': 'string',
                    'enum': ['read', 'write', 'append', 'list', 'delete'],
                    'description': "操作类型: 'read'/'write'/'append'/'list'/'delete'",
                },
                'filepath': {
                    'type': 'string',
                    'description': '文件路径（相对或绝对路径）',
                },
                'content': {
                    'type': 'string',
                    'description': '要写入/追加的内容（仅 write/append 时需要）',
                },
            },
            'required': ['operation', 'filepath'],
        }

    SAFE_DIR = os.path.realpath(
        os.path.join(os.path.dirname(__file__), '..', 'workspace')
    )

    def execute(
        self, operation: str = '', filepath: str = '',
        content: str = '', **kwargs
    ) -> str:
        # ---- 确保工作目录存在 ----
        os.makedirs(self.SAFE_DIR, exist_ok=True)

        # ---- 路径校验 ----
        if not filepath or not filepath.strip():
            return '错误: 文件路径不能为空。'

        filepath = filepath.strip()
        basename = os.path.basename(filepath)

        if not basename:
            return (
                f"错误: 无效的文件路径 '{filepath}'，"
                '无法解析出文件名。'
            )

        full_path = os.path.join(self.SAFE_DIR, basename)

        # 实数路径双重校验：确保解析后仍在 SAFE_DIR 内
        try:
            real_path = os.path.realpath(full_path)
        except (ValueError, OSError):
            return f"错误: 无法解析路径 '{filepath}'。"

        if not real_path.startswith(self.SAFE_DIR + os.sep) and real_path != self.SAFE_DIR:
            return (
                f"错误: 路径遍历被拒绝 -- '{filepath}' 不在工作目录内。"
            )

        # ---- 分发操作 ----
        if operation == 'read':
            return self._do_read(full_path, filepath)
        elif operation == 'write':
            return self._do_write(full_path, filepath, content)
        elif operation == 'append':
            return self._do_append(full_path, filepath, content)
        elif operation == 'list':
            return self._do_list()
        elif operation == 'delete':
            return self._do_delete(full_path, filepath)
        else:
            ops = ['read', 'write', 'append', 'list', 'delete']
            return f"错误: 不支持的操作 '{operation}'。仅支持 {', '.join(ops)}。"

    # ========== 具体操作 ==========

    def _do_read(self, full_path: str, filepath: str) -> str:
        if not os.path.exists(full_path):
            return f"错误: 文件 '{filepath}' 不存在。"

        if not os.path.isfile(full_path):
            return f"错误: '{filepath}' 不是文件。"

        file_size = os.path.getsize(full_path)
        if file_size > MAX_READ_SIZE:
            kb = file_size / 1024
            limit_kb = MAX_READ_SIZE / 1024
            return (
                f"错误: 文件 '{filepath}' 过大 ({kb:.0f} KB)，"
                f"读取上限为 {limit_kb:.0f} KB。"
            )

        try:
            with open(full_path, 'r', encoding='utf-8') as f:
                data = f.read()
            return (
                f"文件 '{filepath}' 内容 ({file_size} 字节):\n{data}"
            )
        except UnicodeDecodeError:
            return f"错误: 文件 '{filepath}' 不是有效的 UTF-8 文本。"
        except Exception as e:
            return f"文件读取出错: {str(e)}"

    def _do_write(self, full_path: str, filepath: str, content: str) -> str:
        ext = os.path.splitext(filepath)[1].lower()
        if ext and ext not in ALLOWED_EXTENSIONS:
            return (
                f"错误: 不支持的文件扩展名 '{ext}'。"
                f'允许的类型: {", ".join(sorted(ALLOWED_EXTENSIONS))}'
            )

        if not content:
            return '错误: 写入内容不能为空。'

        content_bytes = content.encode('utf-8')
        if len(content_bytes) > MAX_WRITE_SIZE:
            kb = len(content_bytes) / 1024
            limit_kb = MAX_WRITE_SIZE / 1024
            return (
                f"错误: 写入内容过大 ({kb:.0f} KB)，"
                f"上限为 {limit_kb:.0f} KB。"
            )

        try:
            with open(full_path, 'w', encoding='utf-8') as f:
                f.write(content)
            return (
                f"成功写入文件 '{filepath}' "
                f"({len(content_bytes)} 字节)"
            )
        except Exception as e:
            return f"文件写入出错: {str(e)}"

    def _do_append(self, full_path: str, filepath: str, content: str) -> str:
        if not content:
            return '错误: 追加内容不能为空。'

        if not os.path.exists(full_path):
            return f"错误: 文件 '{filepath}' 不存在，无法追加。请使用 write 创建。"

        if not os.path.isfile(full_path):
            return f"错误: '{filepath}' 不是文件。"

        existing_size = os.path.getsize(full_path)
        append_bytes = content.encode('utf-8')
        new_size = existing_size + len(append_bytes)

        if new_size > MAX_READ_SIZE:
            kb_new = new_size / 1024
            limit_kb = MAX_READ_SIZE / 1024
            return (
                f"错误: 追加后文件将达 {kb_new:.0f} KB，"
                f"超出上限 {limit_kb:.0f} KB。"
            )

        try:
            with open(full_path, 'a', encoding='utf-8') as f:
                f.write(content)
            return (
                f"成功追加到文件 '{filepath}' "
                f"(+{len(append_bytes)} 字节, 总计 {new_size} 字节)"
            )
        except Exception as e:
            return f"文件追加出错: {str(e)}"

    def _do_list(self) -> str:
        try:
            files = sorted(os.listdir(self.SAFE_DIR))
        except Exception as e:
            return f"列出文件出错: {str(e)}"

        if not files:
            return '工作目录为空，没有文件。'

        lines = [f'工作目录中的文件 ({len(files)} 个):']
        for name in files:
            fpath = os.path.join(self.SAFE_DIR, name)
            if os.path.isfile(fpath):
                size = os.path.getsize(fpath)
                lines.append(f'  - {name} ({size} 字节)')
            else:
                lines.append(f'  - {name}/ (目录)')
        return '\n'.join(lines)

    def _do_delete(self, full_path: str, filepath: str) -> str:
        if not os.path.exists(full_path):
            return f"错误: 文件 '{filepath}' 不存在，无法删除。"

        if not os.path.isfile(full_path):
            return f"错误: '{filepath}' 不是文件，无法删除。"

        try:
            os.remove(full_path)
            return f"成功删除文件 '{filepath}'。"
        except Exception as e:
            return f"文件删除出错: {str(e)}"
