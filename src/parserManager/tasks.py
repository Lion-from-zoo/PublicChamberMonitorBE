# tasks.py
import os
import subprocess
import sys

from src.parserManager.config import celery_app


@celery_app.task(bind=True)
def run_ishimpravda_spider(self, spider_args: dict):
    """
    Запускает `scrapy crawl ishimpravda` как отдельный процесс.
    Возвращает код возврата и последние строки лога.
    """
    command = [
        "scrapy",
        "crawl",
        "ishimpravda",
        "-a",
        f"query={spider_args['query']}",
        "-a",
        f"chapter={spider_args.get('chapter', 'all')}",
        "-a",
        f"month={spider_args.get('month', '10')}",
        "-a",
        f"year={spider_args.get('year', '2026')}",
        "-a",
        f"mode={spider_args.get('mode', '2')}",
        "-s",
        "LOG_LEVEL=DEBUG",
        "-O",
        "output_test_task.json",
    ]

    # start_new_session=True изолирует процесс в новой группе,
    # что упрощает его завершение при необходимости.
    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        # убираем start_new_session=True (POSIX-only)
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
        if sys.platform == "win32"
        else 0,
        cwd="src/parser",
    )

    try:
        stdout, stderr = process.communicate(timeout=3600)  # максимум 1 час
    except subprocess.TimeoutExpired:
        # Принудительно завершаем группу процессов
        os.kill(process.pid, 9)
        stdout, stderr = process.communicate()
        raise RuntimeError("Spider exceeded time limit and was killed")

    if process.returncode != 0:
        raise RuntimeError(
            f"Spider failed with code {process.returncode}.\n"
            f"--- STDOUT ---\n{stdout.decode('utf-8', errors='ignore')}\n"
            f"stderr: {stderr.decode('utf-8', errors='ignore')[:2000]}"
        )

    return {
        "returncode": process.returncode,
        "stdout_tail": stdout.decode("utf-8", errors="ignore")[-1000:],
    }
