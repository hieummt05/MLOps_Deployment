"""Application startup/shutdown, including the existing embedded worker."""

from contextlib import asynccontextmanager
import asyncio
import threading
from db.runtime import runtime
from db.models import Base, BaseHitl


def application_lifespan(initialize_resources=True, start_worker=True):
    @asynccontextmanager
    async def lifespan(app):
        stop = threading.Event()
        thread = crawler = None
        try:
            if initialize_resources:
                runtime.initialize()
                Base.metadata.create_all(bind=runtime.engine)
                try:
                    BaseHitl.metadata.create_all(bind=runtime.engine_hitl)
                except Exception as error:
                    print(f"MySQL Init Error: {error}")
                from db.bootstrap import migrate_db

                migrate_db()
            if start_worker:
                from workers.review_worker import redis_worker

                thread = threading.Thread(
                    target=redis_worker, args=(stop,), daemon=True
                )
                thread.start()
                import os
                if os.getenv("CRAWL_WORKER") == "1":
                    from workers.crawl import run
                    crawler = threading.Thread(target=run,args=(stop,),daemon=True)
                    crawler.start()
            yield
        finally:
            stop.set()
            if crawler:
                await asyncio.to_thread(crawler.join)
            if thread is not None:
                # Finish the in-flight item before disposing its database clients.
                await asyncio.to_thread(thread.join)
            if initialize_resources:
                runtime.close()

    return lifespan
