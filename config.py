"""Garlicrox.to IDs and texts for the custom bot."""

GUILD_ID = 1517568078416838696

# Verification gate. False = new joiners get member roles automatically
# (Rafi turned verification off temporarily on 2026-12-11). Set True to
# restore the Verify Now flow.
VERIFY_ENABLED = False

ROLES = {
    "owner": 1580553126363013161,
    "co_owner": 1580563905938460863,
    "bot": 1580576642428829826,
    "verified": 1580566307219312750,
    "member": 1580570592963207280,
    "unverified": 1580574481678737528,
    "jailed": 1580574780464042078,
    "blacklisted": 1580575324742221885,
    "editor": 1580570600253034516,
    "minecraft": 1580568153648533608,
    "roblox": 1580570513103786095,
    "gamer": 1580570544863051907,
    "announcement_ping": 1580570537028096191,
    "giveaway_ping": 1580570440189870251,
    "yt_upload_ping": 1580570504182505572,
}

SOFTWARE_ROLES = {
    "After Effects": 1580664693650096249,
    "Premiere Pro": 1580664698913824932,
    "CapCut": 1580664703963635833,
    "Alight Motion": 1580664708988534855,
}
SOFTWARE_MAX = 2

AGE_ROLES = {
    "13 - 17": 1580664714525155408,
    "17 - 22": 1580664720523006074,
    "22 - 25": 1580664725711093810,
    "25+": 1580664731960746125,
}

GENDER_ROLES = {
    "Boy": 1580664737484513281,
    "Girl": 1580664743075782676,
}

CHANNELS = {
    "verify_now": 1580583308499361792,
    "rules": 1580585358284824686,
    "welcome": 1580584616115306506,
    "good_bye": 1580584668330332312,
    "global_chat": 1580586692761620581,
    "promotion": 1580586729742536765,  # edits channel
    "logs": 1580681424841736294,
    "staff_chat": 1580590501743042685,
    "setup": 1580762287122288751,
    "promo_requests": 1580821202388123748,
    "jail": 1580584023867007017,
    "blacklist": 1580584075113009222,
    "edits": 1580786094490779750,
}
# setup channel + promo-requests channel IDs are created at deploy and stored in DB config.

PROMO_DAILY_LIMIT = 3

REJECT_REASONS = [
    "Video quality is too low",
    "Does not match our server standard",
    "Not an edit / wrong content type",
    "Already promoted recently",
    "Other (write your own reason)",
]

STICKY_TEXT = (
    "🎬 **Want to promote your edit?**\n"
    "Submit your video link below. Our staff will review it, "
    "and approved edits will be featured in this channel."
)

WELCOME_TEXT = (
    "Welcome to **Garlicrox.to**, {user}! 🎉\n"
    "Please read the rules and verify yourself to unlock the full server."
)

GOODBYE_TEXT = "**{user}** has left Garlicrox.to. 👋"

VERIFY_TEXT = (
    "👋 **Welcome to Garlicrox.to!**\n"
    "Click **Verify Now** below, answer two quick questions, and the full server will open for you."
)

RULES = {
    "chat": (
        "💬 **Chat Rules**\n"
        "1. Be respectful to everyone. No hate speech, harassment, or bullying.\n"
        "2. No spam, flooding, or excessive caps.\n"
        "3. No self-promotion outside the promotion channel.\n"
        "4. No NSFW, gore, or offensive content.\n"
        "5. No advertising other servers without staff permission.\n"
        "6. Keep conversations in the right channels.\n"
        "7. No sharing personal information of others.\n"
        "8. Follow Discord's Terms of Service and Community Guidelines."
    ),
    "voice": (
        "🎙️ **Voice Rules**\n"
        "1. No screaming, ear-rape, or loud background noise.\n"
        "2. No soundboard or music spam.\n"
        "3. Respect others' turn to speak; do not talk over people.\n"
        "4. No recording others without their permission.\n"
        "5. Staff can move, mute, or disconnect disruptive users."
    ),
    "staff": (
        "🛡️ **Staff Rules**\n"
        "1. Staff decisions are final; appeal through a ticket, not in chat.\n"
        "2. Do not argue with staff in public channels.\n"
        "3. Impersonating staff is strictly prohibited.\n"
        "4. Report rule-breakers to staff instead of fighting back.\n"
        "5. Breaking rules can lead to warn, timeout, jail, kick, or ban depending on severity."
    ),
}
