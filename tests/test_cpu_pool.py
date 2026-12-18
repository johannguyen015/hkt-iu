"""tools/groups/tagqueue.CpuPool: slots share the machine's vCPU."""

import threading
import time

from tools.groups.tagqueue import CpuPool


def test_four_thread_file_waits_for_the_others():
    pool = CpuPool(4)
    pool.take(2)
    pool.take(2)
    got = []
    t = threading.Thread(target=lambda: (pool.take(4), got.append(time.time())))
    t.start()
    time.sleep(0.2)
    assert not got
    pool.give(2)
    time.sleep(0.1)
    assert not got
    pool.give(2)
    t.join(2)
    assert got and pool.free == 0


def test_more_threads_than_the_machine_takes_all():
    pool = CpuPool(2)
    pool.take(4)
    assert pool.free == 0
    pool.give(4)
    assert pool.free == 2
