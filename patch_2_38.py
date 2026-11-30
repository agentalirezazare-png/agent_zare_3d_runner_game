from pathlib import Path
p=Path(r"C:\Users\Dell\Downloads\agent_zare_3d_runner_cinematic_2_37.py")
o=Path(r"C:\Users\Dell\Downloads\agent_zare_3d_runner_cinematic_2_38.py")
s=p.read_text(encoding="utf-8")
s=s.replace("GALACTIC RUNNER 2.37","GALACTIC RUNNER 2.38")
s=s.replace("AGENT ZARE | GALACTIC RUNNER 2.37","AGENT ZARE | GALACTIC RUNNER 2.38")
old='''    AUDIO["land"] = _tone(115, 70, .12, .18)
    # Three blended engine bands create a rising motorcycle rev without external assets.
'''
new='''    AUDIO["land"] = _tone(115, 70, .12, .18)
    # Short rising rev burst gives a clear throttle response when nitro engages.
    AUDIO["rev"] = _tone(92, 310, .34, .38, .07)
    # Three blended engine bands create a rising motorcycle rev without external assets.
'''
assert old in s
s=s.replace(old,new)
s=s.replace("running = True\\n\\nwhile running:", "running = True\\n_last_boost_audio = False\\n\\nwhile running:")
old2='''    game.update(pygame.key.get_pressed(), mdir)
    if ENGINE_LOOPS:
'''
new2='''    game.update(pygame.key.get_pressed(), mdir)
    _boost_audio_now = (game.state == "play" and not game.paused and
                        (game.boost_t > 0 or game.special_t > 0))
    if _boost_audio_now and not _last_boost_audio:
        sfx("rev", 0.78)
    _last_boost_audio = _boost_audio_now
    if ENGINE_LOOPS:
'''
assert old2 in s
s=s.replace(old2,new2)
o.write_text(s,encoding="utf-8")
print("PATCHED",o)
print("REV_EVENT", 'sfx("rev", 0.78)' in s)
print("VERSION_238", "GALACTIC RUNNER 2.38" in s)
