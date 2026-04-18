from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from edumail_api import EdumailClient, EdumailApiError  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="edumail.su 临时邮箱真实调用示例",
    )
    parser.add_argument(
        "--domain",
        help="目标域名，例如 neo.oxfor.edu.pl；不传则使用站点当前默认域名",
    )
    parser.add_argument(
        "--username",
        help="指定用户名；传入后调用 create_email()，否则调用 create_random_email()",
    )
    parser.add_argument(
        "--poll",
        action="store_true",
        help="创建邮箱后立即轮询收件箱",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=5.0,
        help="轮询间隔秒数，默认 5",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=60.0,
        help="轮询超时时间秒数，默认 60",
    )
    parser.add_argument(
        "--base-url",
        default="https://edumail.su",
        help="站点根地址，默认 https://edumail.su",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    client = EdumailClient(base_url=args.base_url)

    try:
        page = client.bootstrap()
        print("[+] /mailbox 初始化成功")
        print(f"[+] 解析到组件: {', '.join(sorted(page.components))}")
        print(f"[+] 当前邮箱: {client.current_email}")
        print(f"[+] 可用域名数量: {len(client.available_domains)}")

        if args.username:
            result = client.create_email(args.username, domain=args.domain)
            print(f"[+] 已创建自定义邮箱: {result.email}")
        else:
            result = client.create_random_email(domain=args.domain)
            print(f"[+] 已创建随机邮箱: {result.email}")

        print("[+] 邮箱历史列表:")
        for item in result.emails:
            print(f"    - {item}")

        if not args.poll:
            state = client.fetch_messages(email=result.email)
            print(f"[+] 当前邮件数: {len(state.messages)}")
            print(json.dumps(mailbox_to_dict(state), ensure_ascii=False, indent=2))
            return 0

        print(f"[+] 开始轮询收件箱: interval={args.interval}s timeout={args.timeout}s")
        state = client.poll_messages(
            email=result.email,
            interval_seconds=args.interval,
            timeout_seconds=args.timeout,
        )
        print(f"[+] 收到邮件 {len(state.messages)} 封")
        print(json.dumps(mailbox_to_dict(state), ensure_ascii=False, indent=2))
        return 0
    except TimeoutError:
        print("[-] 轮询超时：在指定时间内未收到任何邮件", file=sys.stderr)
        return 2
    except EdumailApiError as error:
        print(f"[-] API 调用失败: {error}", file=sys.stderr)
        return 1
    except Exception as error:  # noqa: BLE001
        print(f"[-] 未预期异常: {error}", file=sys.stderr)
        return 99


def mailbox_to_dict(state) -> dict:
    return {
        "email": state.email,
        "error": state.error,
        "initial": state.initial,
        "overflow": state.overflow,
        "deleted": list(state.deleted),
        "messages": [
            {
                "id": message.id,
                "subject": message.subject,
                "sender_email": message.sender_email,
                "sender_name": message.sender_name,
                "date": message.date,
                "datediff": message.datediff,
                "timestamp": None
                if message.timestamp is None
                else {
                    "date": message.timestamp.date,
                    "timezone_type": message.timestamp.timezone_type,
                    "timezone": message.timestamp.timezone,
                },
                "content": message.content,
            }
            for message in state.messages
        ],
    }


if __name__ == "__main__":
    raise SystemExit(main())
