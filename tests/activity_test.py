"""Who is speaking / being translated in a conversation (rooms.py only: no server, no translator).

Run:  python tests/activity_test.py"""
import asyncio, os, sys, time

os.environ["POLYGO_ROOM_SPEAKING_SECONDS"] = "1"           # so that "went quiet" can be tested quickly
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import rooms

results = []


def check(label, cond, extra=""):
    results.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + label + (("  -> " + str(extra)) if extra != "" else ""))


async def waiting_poll(room, who, since, av):
    """A phone waiting for news; returns (seconds it waited, answer)."""
    t = time.monotonic()
    d = await room.poll(who.pid, since, 8, av)
    return time.monotonic() - t, d


async def main():
    room = rooms.create(4)
    a = await room.join("Maya", "English", "informal")
    b = await room.join("Jonas", "German", "informal")
    d = await room.poll(b.pid, 0, 0, 0)
    since = d["last"]
    check("nobody is doing anything at first", d["activity"] == [] and d["av"] == 0, d)

    task = asyncio.create_task(waiting_poll(room, b, since, d["av"]))
    await asyncio.sleep(0.2)
    await room.set_speaking(a, True)
    took, d = await task
    check("a waiting phone hears at once that someone started speaking", took < 1.5, round(took, 2))
    check("it says who is speaking", d["activity"] == [{"name": "Maya", "state": "speaking"}], d["activity"])
    check("no message and no words are sent with it", d["events"] == [] and "text" not in str(d["activity"]))
    check("the speaker is not told about themselves", room.activity(a) == [], room.activity(a))

    v = room.act_ver
    await room.set_speaking(a, True)
    check("repeating 'still speaking' wakes nobody", room.act_ver == v)

    task = asyncio.create_task(waiting_poll(room, b, since, d["av"]))
    await asyncio.sleep(0.2)
    await room.begin_translating(a)
    took, d = await task
    check("speaking turns into translating", d["activity"] == [{"name": "Maya", "state": "translating"}], d["activity"])

    task = asyncio.create_task(waiting_poll(room, b, since, d["av"]))
    await asyncio.sleep(0.2)
    await room.post(a, "Hello", {"German": "Hallo"}, None, True)
    await room.end_translating(a)                       # the same order the server uses
    took, d = await task
    check("the message and the end of the note arrive in the same answer",
          [e["text"] for e in d["events"]] == ["Hallo"] and d["activity"] == [], d)
    since = d["last"]

    await room.begin_translating(a)
    await room.begin_translating(a)
    await room.end_translating(a)
    check("with two messages on the way, the note stays until both are done",
          room.activity(b) == [{"name": "Maya", "state": "translating"}], room.activity(b))
    await room.end_translating(a)
    check("then it goes away", room.activity(b) == [])

    await room.set_speaking(a, True)
    await room.set_speaking(a, False)
    check("closing the microphone clears it", room.activity(b) == [])

    await room.set_speaking(a, True)
    d = await room.poll(b.pid, since, 0, 0)
    took, d = await waiting_poll(room, b, since, d["av"])
    check("a phone that goes quiet stops counting as speaking, and the others are told",
          d["activity"] == [] and took < 7, (round(took, 2), d["activity"]))

    await room.set_speaking(a, True)
    await room.leave(a)
    check("someone who leaves is no longer shown", room.activity(b) == [])

    task = asyncio.create_task(room.poll(b.pid, room.last_id, 1))
    await asyncio.sleep(0.2)
    await room.touch()
    await asyncio.sleep(0.3)
    check("a page from before this change (no activity number) is not woken early", not task.done())
    await task

    print(f"\n{sum(results)}/{len(results)} passed")
    sys.exit(0 if all(results) else 1)


asyncio.run(main())
