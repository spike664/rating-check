"""Wyscout event and tag ids used by the metrics.

Ids and labels are taken from the dataset's own mapping files (eventid2name.csv and
tags2name.csv on figshare); tests check them against those files when they are present.
"""

# Events
DUEL, FOUL, FREE_KICK, PASS, SHOT = 1, 2, 3, 8, 10

# Sub-events
AIR_DUEL = 10
GROUND_ATTACKING_DUEL = 11
GROUND_DEFENDING_DUEL = 12
GROUND_LOOSE_BALL_DUEL = 13
FOUL_SUBEVENTS = {20, 21, 22, 23, 24, 25, 26, 27}
FOUL_PLAIN, HAND_FOUL, LATE_CARD_FOUL, OUT_OF_GAME_FOUL = 20, 21, 22, 23
PROTEST, SIMULATION, TIME_LOST_FOUL, VIOLENT_FOUL = 24, 25, 26, 27
PENALTY = 35
FREE_KICK_SHOT = 33
CROSS, HAND_PASS, HEAD_PASS, HIGH_PASS, LAUNCH, SIMPLE_PASS, SMART_PASS = 80, 81, 82, 83, 84, 85, 86

# Tags
GOAL, OWN_GOAL = 101, 102
LEFT_FOOT, RIGHT_FOOT, HEAD_BODY = 401, 402, 403
SLIDING_TACKLE = 1601
RED_CARD, YELLOW_CARD, SECOND_YELLOW = 1701, 1702, 1703
LOST, NEUTRAL, WON = 701, 702, 703
ACCURATE, NOT_ACCURATE = 1801, 1802

EXPECTED_SUBEVENT_LABELS = {
    AIR_DUEL: "Air duel",
    GROUND_ATTACKING_DUEL: "Ground attacking duel",
    GROUND_DEFENDING_DUEL: "Ground defending duel",
    PENALTY: "Penalty",
    FREE_KICK_SHOT: "Free kick shot",
    CROSS: "Cross",
    SIMPLE_PASS: "Simple pass",
    HIGH_PASS: "High pass",
    LAUNCH: "Launch",
}
EXPECTED_TAG_LABELS = {
    GOAL: "Goal",
    HEAD_BODY: "head/body",
    SLIDING_TACKLE: "sliding_tackle",
    LOST: "lost",
    WON: "won",
    ACCURATE: "accurate",
    NOT_ACCURATE: "not accurate",
}
