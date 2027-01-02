import pytest

from little_generals import pace
from little_generals.climb import Climber
from little_generals.layout import BY_NAME
from little_generals.pace import Pace
from little_generals.profile import Profile
from little_generals.sight import Sight
from tests.game import Clock, FakeReader, Game

FIGHTS = ["next", "next", "loss", "loss", "next", "next", "loss", "next"]
SIZES = [(1440, 2560), (1080, 1920), (720, 1280), (900, 1600), (540, 960), (1080, 2400), (1200, 1600), (1600, 900)]


def play(path, size=(720, 1280), fights=FIGHTS, **options):
    clock = Clock()
    game, reader = Game(clock, fights, size), FakeReader(clock)
    reader.game = game
    sight = Sight(Profile(path), reader, clock)
    climber = Climber(game, sight, Pace(clock, clock.sleep), clock, clock.sleep)
    began = clock()
    result = climber.climb(began + 600, **options)
    return game, reader, sight, result, clock() - began


@pytest.mark.parametrize("size", SIZES)
def test_a_new_emulator_is_learned_once_and_then_played_without_reading(tmp_path, size):
    path = tmp_path / "profile.npz"
    game, reader, sight, result, first = play(path, size)
    assert (result.ended, result.fights, result.losses) == ("locked", 8, 3)
    assert game.stray == []
    assert reader.calls > 0
    assert sight.profile.missing() == []

    game, reader, _, result, second = play(path, size)
    assert (result.ended, result.fights, result.losses) == ("locked", 8, 3)
    assert game.stray == []
    assert reader.calls == 0
    assert game.partial > 20
    assert second < first


def test_a_button_that_moved_is_learned_again(tmp_path):
    path = tmp_path / "profile.npz"
    play(path)
    profile = Profile(path)
    left, top, right, bottom = profile.learned["loss"].box
    profile.learned["loss"].box = (left - 90, top - 90, right - 90, bottom - 90)
    profile.save()
    _, reader, sight, result, _ = play(path)
    assert (result.ended, result.losses) == ("locked", 3)
    assert reader.calls > 0
    assert sight.profile.learned["loss"].box == (left, top, right, bottom)


def test_only_the_sea_fights_are_slowed_down_and_by_at_least_five_percent(tmp_path, monkeypatch):
    path = tmp_path / "profile.npz"
    play(path)

    def times():
        game, _, _, _, whole = play(path, fights=["next"] * 20)
        walk = game.stage_at - 1000
        return walk, whole - walk

    limited_walk, limited_fights = times()
    monkeypatch.setattr(pace, "SLOWDOWN", 1.0)
    walk, fights = times()
    assert limited_walk - walk < 0.1
    assert 1.05 <= limited_fights / fights < 1.08


def test_the_hero_challenge_is_not_slowed_down(tmp_path, monkeypatch):
    path = tmp_path / "profile.npz"
    stars = ["confirm"] * 5
    play(path, fights=stars, mode="hero")
    usual = play(path, fights=stars, mode="hero")[4]
    monkeypatch.setattr(pace, "SLOWDOWN", 3.0)
    assert play(path, fights=stars, mode="hero")[4] == usual


def test_the_first_run_is_slowed_down_too(tmp_path, monkeypatch):
    first = play(tmp_path / "a.npz", fights=["next"] * 4)[4]
    monkeypatch.setattr(pace, "SLOWDOWN", 3.0)
    assert play(tmp_path / "b.npz", fights=["next"] * 4)[4] > first


def test_walking_without_fighting_stops_at_the_stage_page(tmp_path):
    game, _, sight, result, _ = play(tmp_path / "profile.npz", fight=False)
    assert (result.ended, result.fights) == ("ready", 0)
    assert (game.screen, game.after) == ("stage", None)
    assert all(sight.settled(name) for name in ("login", "city", "adventure", "realm", "entry", "stage"))


def test_the_fight_limit_is_kept(tmp_path):
    assert play(tmp_path / "profile.npz", max_fights=2)[3].fights == 2


def test_the_hero_challenge_is_learned_and_ends_when_nothing_is_left(tmp_path):
    path = tmp_path / "profile.npz"
    stars = ["confirm"] * 5
    game, _, sight, result, _ = play(path, fights=stars, mode="hero")
    assert (result.ended, result.fights) == ("finished", 5)
    assert game.stray == []
    assert sight.profile.missing("hero") == []
    assert set(sight.profile.missing("sea")) == {"next", "loss", "stage", "entry"}

    game, reader, _, result, _ = play(path, fights=stars, mode="hero")
    assert (result.ended, result.fights, reader.calls) == ("finished", 5, 0)
    assert play(path, fights=stars, mode="hero", max_fights=2)[3].fights == 2


def test_the_hero_fights_never_press_the_menu_behind_a_closing_page(tmp_path):
    path = tmp_path / "profile.npz"
    for _ in range(3):
        game, _, _, result, _ = play(path, fights=["confirm"] * 5, mode="hero")
        assert (game.lost_ways, result.ended, result.fights) == (0, "finished", 5)


def test_a_wrong_page_on_the_way_does_not_end_the_hero_run(tmp_path):
    path = tmp_path / "profile.npz"
    play(path, fights=["confirm"] * 5, mode="hero")
    game, _, _, result, _ = play(path, fights=["vault", *["confirm"] * 4], mode="hero")
    assert (result.ended, result.fights, game.fights) == ("finished", 5, [])


def test_a_damaged_profile_is_learned_again(tmp_path):
    path = tmp_path / "profile.npz"
    path.write_bytes(b"not a profile")
    assert set(Profile(path).missing()) == {name for name in BY_NAME if BY_NAME[name].mode != "hero"} - {"done"}
    assert play(path)[3].ended == "locked"
