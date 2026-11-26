"""Who the speaker is warned about when a message may not have come across (rooms.py only: no server, no translator).

Run:  python tests/doubt_test.py"""
import asyncio, os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import rooms

results = []


def check(label, cond, extra=""):
    results.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + label + (("  -> " + str(extra)) if extra != "" else ""))


async def main():
    room = rooms.create(5)
    maya = await room.join("Maya", "English", "informal")
    jonas = await room.join("Jonas", "German", "informal")
    anil = await room.join("Anil", "Assamese", "informal")
    tom = await room.join("Tom", "English", "informal")

    def seen(ev, who):
        return room.render(ev, who)

    ev = await room.post(maya, "Hello", {"German": "Hallo", "Assamese": "namaskar"}, None, True)
    check("a good message: the speaker gets no warning", "doubt" not in seen(ev, maya), seen(ev, maya))

    ev = await room.post(maya, "mumble", {"English": "something about bread"}, None, False)
    check("not sure: the speaker is told who needed a translation",
          seen(ev, maya).get("doubt") == ["Jonas", "Anil"], seen(ev, maya).get("doubt"))
    check("someone who speaks the same language is not named", "Tom" not in seen(ev, maya)["doubt"])
    check("listeners are not sent the list", all("doubt" not in seen(ev, who) for who in (jonas, anil, tom)))
    check("listeners still see their own 'not sure' warning", seen(ev, jonas)["ok"] is False)

    ev = await room.post(maya, "Hello", {"German": "Hallo", "Assamese": "namaskar"}, None, False)
    check("translations exist but the translator was not sure: still warned",
          seen(ev, maya).get("doubt") == ["Jonas", "Anil"], seen(ev, maya).get("doubt"))

    ev = await room.post(maya, "Hello", {"German": "Hallo"}, None, True)
    check("one language has no translation: only that person is named",
          seen(ev, maya).get("doubt") == ["Anil"], seen(ev, maya).get("doubt"))

    late = await room.join("Priya", "Hindi", "informal")
    check("someone who joined afterwards is not named", seen(ev, maya).get("doubt") == ["Anil"])
    await room.leave(late)

    alone = rooms.create(3)
    a = await alone.join("Maya", "English", "informal")
    b = await alone.join("Tom", "English", "informal")
    ev = await alone.post(a, "Hello", {}, None, True)
    check("everyone speaks the same language: nothing to warn about", "doubt" not in alone.render(ev, a))

    only = rooms.create(3)
    a = await only.join("Maya", "English", "informal")
    ev = await only.post(a, "Hello?", {}, None, True)
    check("nobody else there: nothing to warn about", "doubt" not in only.render(ev, a))

    print(f"\n{sum(results)}/{len(results)} passed")
    sys.exit(0 if all(results) else 1)


asyncio.run(main())
