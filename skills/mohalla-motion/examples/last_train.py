"""The Last Train. A boy waits in the rain with flowers. The last train brings her, and then it does not stop at the next station: it flies to the moon.
Five shots, 15 seconds. One idea, two people, one red umbrella that you can follow through every shot."""
from movie import *

BOY = dict(top="e8b23a", bottom="33405e", hair="short")
GIRL = dict(top="2f8f8a", hair="long", dress=True, scarf="f2d7c0")


def station():
    """The same place is used by three shots, so it is built once here."""
    seed(4)
    ground("30384a", wet=True)
    many([(0, -2, 0, 60, 12.4, .5)], mat("6d6a72", .55, worn=.2))
    many([(0, 4.1, .5, 60, .25, .03)], mat("e8c25a", .6))
    track(6.2, 0)
    city(y=22, w=90, d=8, low=3, high=12)
    for x in (-9, -3.2, 3.2, 9):
        street_lamp(x, 3.4, .5, turn=180 if x > 0 else 0)
    bench(1.9, 2.6, .5)


@shot("rain")
def he_waits(s):
    station()
    fall("rain")
    boy = person(0, 1, .5, turn=25, **BOY)
    boy.hold(umbrella(colour="e0322f"), "right")
    boy.hold(bouquet(), "left")

    def move(t, u):
        boy.reach("right", 78, 12)
        boy.reach("left", 48, 50)
        boy.look(35 * ease(t / 1.2) - 60 * ease((t - 1.5) / .9), 4)      # looks one way, then the other
        return glide(u, (-1.4, -6.2, 1.6), (0, 1, 1.85), (-.3, -3.6, 1.8), (0, 1, 1.95))
    return move


@shot("rain")
def it_comes(s):
    station()
    fall("rain")
    boy = person(-1.0, 1.6, .5, turn=150, **BOY)
    boy.hold(umbrella(colour="e0322f"), "right")
    t1 = train(-30, 6.2)

    def move(t, u):
        t1.location.x = -14 + 21 * (1 - (1 - u) ** 2)
        boy.reach("right", 78, 12)
        boy.lean(6 * u)
        return glide(u, (2.6, -4.6, 1.9), (-1.6, 4, 1.9), (1.2, -4.2, 2.0), (-.4, 4, 2.0), lens=30)
    return move


@shot("rain")
def she_is_here(s):
    station()
    fall("rain")
    train(9, 6.2)
    boy = person(-.62, 1.2, .5, turn=72, **BOY)
    girl = person(.55, 1.2, .5, turn=-72, **GIRL)
    boy.hold(umbrella(colour="e0322f", handle=1.15), "right")
    boy.hold(bouquet(), "left")
    love = heart(0, 1.1, 2.9, size=.01)

    def move(t, u):
        boy.reach("right", 88, 20, out=-6)
        boy.reach("left", 40 + 38 * ease(t / .8), 30 - 25 * ease(t / .8))        # gives her the flowers
        girl.reach("right", 70 * ease((t - .5) / .6), 25)
        girl.look(0, 6 * ease(t), 8 * ease((t - 1) / .6))
        boy.look(0, -3)
        k = ease((t - 1.1) / .35)
        love.scale = (max(.01, .26 * k * (1 + .12 * math.sin(t * 9))),) * 3
        love.location.z = 2.12 + .06 * t
        return glide(u, (.7, -4.0, 1.9), (0, 1.2, 2.05), (-.5, -3.1, 1.9), (0, 1.2, 2.08))
    return move


@shot("night")
def it_flies(s):
    city(0, 4, -13, w=70, d=70, low=3, high=11, lit=.45)
    ground("121a3a", z=-13)
    stars(low=5)
    moon(15, 95, 34, 10)
    clouds = [cloud(x, y, z, w=w, colour="8f9cd8", glow=.06) for x, y, z, w in ((-8, 9, -3, 7), (9, 14, -1, 9), (3, 5, -4.5, 5), (-14, 24, 3, 10))]
    t1 = train(0, 10, cars=5)
    fall("sparks", w=10, near=6, far=12, high=9)

    def move(t, u):
        x = -4 + 13 * u
        t1.location = (x, 10, -2 + 5.5 * u)
        t1.rotation_euler = (0, -.33 + .05 * math.sin(t * 2), 0)          # nose up
        for i, c in enumerate(clouds):
            c.location.x += -.004 * i
        return glide(u, (-1, -9, 1.5), (-3, 10, -1), (3, -7.5, 2.2), (4, 10, 2.6), lens=26)
    return move


@shot("night", sun_w=2.2)
def on_the_roof(s):
    stars()
    moon(0, 60, 11, 12.5)
    t1 = train(5.5, 0, -3.05, cars=3)
    boy = person(-.42, -.3, -.02, **BOY)
    girl = person(.36, -.3, -.02, **GIRL)
    boy.hold(umbrella(colour="e0322f", handle=1.1), "right")
    for x, y, z, w in ((-5, 8, -4, 9), (6, 11, -4.6, 11), (0, 5, -5.6, 8), (-9, 22, -3, 14), (10, 26, -2, 14)):
        cloud(x, y, z, w=w, colour="9aa6e0", glow=.08)
    fall("sparks", w=6, near=-2, far=8, high=8)

    def move(t, u):
        for p, side in ((boy, 1), (girl, -1)):
            p.at(p.home[0], -1.02, -.45, 0)
            p.sit(.45, .16 * math.sin(t * 2.2))
        lean = ease((t - .7) / .9)
        girl.lean(0, -9 * lean)                                            # her head comes to his shoulder
        girl.look(-18 * lean, 0, -12 * lean)
        boy.look(20 * lean, -2)
        boy.reach("right", 62, 40, out=8)
        return glide(u, (0, -5.4, .9), (0, 0, 1.0), (0, -8.2, 1.5), (0, 0, 1.6))
    return move
