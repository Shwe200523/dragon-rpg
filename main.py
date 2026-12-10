# ==========================================
#  勇者とドラゴン（PyScript版 かんたんRPG）
# ==========================================
import asyncio   # 「少し待つ」ために使う
import random    # ランダムな数を作るために使う
from pyscript import document, when

# ----- ゲームの設定（数字を変えるとむずかしさが変わる） -----
HERO_MAX_HP = 60      # 勇者のさいだいHP
HERO_MAX_MP = 20      # 勇者のさいだいMP
DRAGON_MAX_HP = 150   # ドラゴンのさいだいHP
HERB_MAX = 3          # やくそうの数
HERB_HEAL = 25        # やくそうで回復する量
CRITICAL_RATE = 0.2   # 会心の一撃が出る確率（0.2 = 5回に1回くらい）
WAIT = 0.7            # メッセージとメッセージの間の時間（秒）

# ----- ゲームの状態（変わっていく値） -----
hero_hp = HERO_MAX_HP
hero_mp = HERO_MAX_MP
herbs = HERB_MAX
dragon_hp = DRAGON_MAX_HP
dragon_charging = False   # ドラゴンが大技を「ため」ているか
dragon_angry = False      # ドラゴンが怒っているか
turn = 0                  # 何ターン目か


# ------------------------------------------
#  画面を書きかえる関数
# ------------------------------------------
def show(selector):
    document.querySelector(selector).classList.remove("hidden")


def hide(selector):
    document.querySelector(selector).classList.add("hidden")


async def say(message, css_class=""):
    """メッセージを1行出して、少し待つ（本物のRPGっぽく）"""
    log = document.querySelector("#log")
    p = document.createElement("p")
    p.textContent = message
    if css_class:
        p.classList.add(css_class)
    log.appendChild(p)
    log.scrollTop = log.scrollHeight  # いちばん下までスクロール
    await asyncio.sleep(WAIT)


def clear_log():
    """メッセージを全部消す"""
    document.querySelector("#log").innerHTML = ""


def update_bar(bar_id, value, max_value):
    """バーの長さを変える（3割以下で赤くなる）"""
    percent = value / max_value * 100
    fill = document.querySelector(f"#{bar_id}-fill")
    fill.style.width = f"{percent}%"
    if percent <= 30:
        fill.classList.add("low")
    else:
        fill.classList.remove("low")


def update_screen():
    """画面の数字とバーをまとめて更新する"""
    update_bar("hero-hp", hero_hp, HERO_MAX_HP)
    update_bar("hero-mp", hero_mp, HERO_MAX_MP)
    update_bar("dragon-hp", dragon_hp, DRAGON_MAX_HP)
    document.querySelector("#hero-hp-text").textContent = f"{hero_hp}/{HERO_MAX_HP}"
    document.querySelector("#hero-mp-text").textContent = f"{hero_mp}/{HERO_MAX_MP}"
    document.querySelector("#herb-count").textContent = f"のこり{herbs}"


def play_animation(selector, class_name):
    """アニメーションを最初から再生する（揺れる・点滅する など）"""
    element = document.querySelector(selector)
    element.classList.remove(class_name)
    element.offsetWidth  # ← アニメーションをやり直すためのおまじない
    element.classList.add(class_name)


def pop_number(who, text, color="#fff"):
    """キャラクターの上にダメージの数字をポンッと出す"""
    number = document.querySelector(f"#{who}-damage")
    number.textContent = text
    number.style.color = color
    play_animation(f"#{who}-damage", "pop")


def set_buttons(enabled):
    """行動ボタンをまとめて押せる／押せないにする"""
    for button in document.querySelectorAll("#commands button"):
        button.disabled = not enabled


# ------------------------------------------
#  ダメージを与える／受ける
# ------------------------------------------
def hit_dragon(damage):
    """ドラゴンにダメージを与える"""
    global dragon_hp
    dragon_hp = max(dragon_hp - damage, 0)  # 0より下にはしない
    play_animation("#dragon-sprite", "hit")
    pop_number("dragon", damage)
    update_screen()


def hit_hero(damage):
    """勇者がダメージを受ける（画面が赤く光る）"""
    global hero_hp
    hero_hp = max(hero_hp - damage, 0)
    play_animation("#hero-sprite", "hit")
    play_animation("#flash", "flash")
    pop_number("hero", damage, "#ff6b6b")
    update_screen()


# ------------------------------------------
#  ドラゴンの行動
# ------------------------------------------
async def check_angry():
    """ドラゴンのHPが4割以下になったら怒りモードになる"""
    global dragon_angry
    if not dragon_angry and 0 < dragon_hp <= DRAGON_MAX_HP * 0.4:
        dragon_angry = True
        document.querySelector("#dragon-sprite").classList.add("angry")
        document.querySelector("#dragon-name").textContent = "ドラゴン（いかり）"
        play_animation("#game", "shake")
        await say("ドラゴン「グオオオ！ ニンゲンめ、ゆるさんぞ！」", "talk")
        await say("ドラゴンは いかりで こうげき力が あがった！", "danger")


async def dragon_turn():
    """ドラゴンの番（何をするかはランダムで決まる）"""
    global dragon_charging

    bonus = 5 if dragon_angry else 0  # 怒っているとダメージが増える

    # 前のターンに「ため」ていたら、大技を出す！
    if dragon_charging:
        dragon_charging = False
        play_animation("#dragon-sprite", "attack")
        await say("ドラゴンは はげしい ほのおを はいた！！", "danger")
        damage = random.randint(22, 28) + bonus
        hit_hero(damage)
        play_animation("#game", "shake")
        await say(f"勇者に {damage} のダメージ！")
        return

    dice = random.random()  # 0〜1 のランダムな数
    if dice < 0.15:
        dragon_charging = True
        await say("ドラゴンは 大きく 息を すいこんだ…！", "danger")
        await say("（つぎの ターンは あぶない！）")
    elif dice < 0.25 and not dragon_angry:
        await say("ドラゴンは あくびを している。")
    else:
        play_animation("#dragon-sprite", "attack")
        await say("ドラゴンの つめ こうげき！")
        damage = random.randint(6, 11) + bonus
        hit_hero(damage)
        await say(f"勇者に {damage} のダメージ！")


# ------------------------------------------
#  ゲームの流れ
# ------------------------------------------
def get_rank():
    """何ターンで勝ったかでランクを決める"""
    if turn <= 8:
        return "ランク S：でんせつの勇者！"
    elif turn <= 12:
        return "ランク A：りっぱな勇者！"
    else:
        return "ランク B：がんばった勇者！"


def finish(text, rank=""):
    """ゲームを終わりにして、結果を表示する"""
    document.querySelector("#result-text").textContent = text
    document.querySelector("#rank-text").textContent = rank
    hide("#commands")
    show("#result")


async def check_end():
    """勝ち負けが決まったか調べる。決まったら True を返す"""
    if dragon_hp <= 0:
        document.querySelector("#dragon-sprite").style.opacity = "0"  # ドラゴンが消える
        await say("ドラゴン「ば、ばかな… この わたしが…」", "talk")
        await say("ドラゴンを やっつけた！", "critical")
        finish(f"{turn}ターンで ドラゴンを たおした！", get_rank())
        return True
    if hero_hp <= 0:
        await say("勇者は ちからつきた…", "danger")
        finish("ゲームオーバー")
        return True
    return False  # まだ続く


async def start_turn():
    """勇者が行動する前の準備"""
    global turn
    turn += 1
    set_buttons(False)  # ドラゴンの番が終わるまで押せなくする
    clear_log()


async def end_turn():
    """勇者の行動のあと：勝敗チェック → ドラゴンの番 → もう一度チェック"""
    if await check_end():
        return
    await check_angry()
    await dragon_turn()
    if await check_end():
        return
    await say("コマンドを えらんでください。")
    set_buttons(True)


# ------------------------------------------
#  ボタンが押されたときの処理
# ------------------------------------------
@when("click", "#attack-btn")
async def attack(event):
    """「たたかう」：ふつうのこうげき。たまに会心の一撃"""
    await start_turn()
    play_animation("#hero-sprite", "attack")
    await say("勇者の こうげき！")

    damage = random.randint(8, 14)
    if random.random() < CRITICAL_RATE:  # 会心の一撃？
        damage = damage * 2
        play_animation("#game", "shake")
        await say("かいしんの いちげき！！", "critical")

    hit_dragon(damage)
    await say(f"ドラゴンに {damage} のダメージ！")
    await end_turn()


@when("click", "#magic-btn")
async def magic(event):
    """「まほう」：MP5。かならず当たる ほのおの まほう"""
    global hero_mp
    if hero_mp < 5:
        clear_log()
        await say("MPが たりない！")
        return  # ターンは進まない

    await start_turn()
    hero_mp -= 5
    update_screen()
    await say("勇者は ファイアを となえた！")
    damage = random.randint(16, 22)
    hit_dragon(damage)
    await say(f"ドラゴンに {damage} のダメージ！")
    await end_turn()


@when("click", "#special-btn")
async def special(event):
    """「ひっさつ」：MP10。大ダメージだけど、はずれることもある"""
    global hero_mp
    if hero_mp < 10:
        clear_log()
        await say("MPが たりない！")
        return

    await start_turn()
    hero_mp -= 10
    update_screen()
    await say("勇者「くらえ！ ひっさつ・いなずまぎり！！」", "talk")
    play_animation("#hero-sprite", "attack")

    if random.random() < 0.7:  # 7割の確率で当たる
        damage = random.randint(35, 45)
        hit_dragon(damage)
        play_animation("#game", "shake")
        await say(f"ドラゴンに {damage} の 大ダメージ！！", "critical")
    else:
        await say("しかし ドラゴンは ひらりと かわした！")
    await end_turn()


@when("click", "#herb-btn")
async def use_herb(event):
    """「やくそう」：HPを回復。数にかぎりがある"""
    global hero_hp, herbs
    if herbs == 0:
        clear_log()
        await say("やくそうは もう ない！")
        return

    await start_turn()
    herbs -= 1
    before = hero_hp
    hero_hp = min(hero_hp + HERB_HEAL, HERO_MAX_HP)  # さいだいHPはこえない
    update_screen()
    pop_number("hero", f"+{hero_hp - before}", "#7dff8a")
    await say("勇者は やくそうを つかった！")
    await say(f"HPが {hero_hp - before} 回復した！", "heal")
    await end_turn()


@when("click", "#run-btn")
async def run_away(event):
    """「にげる」：ほとんど失敗する。でも、たまに…？"""
    await start_turn()
    await say("勇者は にげだした！")
    if random.random() < 0.1:  # 1割の確率で成功
        await say("うまく にげきれた！")
        finish("勇者は 村に帰って ねた。", "ランク ？：にげ足の勇者")
        return
    await say("しかし まわりこまれてしまった！")
    await end_turn()


@when("click", "#start-btn")
async def press_start(event):
    """タイトル画面の「ゲームスタート」"""
    hide("#title-screen")
    show("#battle")
    await start_game()


@when("click", "#retry-btn")
async def retry(event):
    """「もう一度遊ぶ」ボタン"""
    await start_game()


# ------------------------------------------
#  ゲームをはじめる
# ------------------------------------------
async def start_game():
    global hero_hp, hero_mp, herbs, dragon_hp
    global dragon_charging, dragon_angry, turn
    hero_hp = HERO_MAX_HP
    hero_mp = HERO_MAX_MP
    herbs = HERB_MAX
    dragon_hp = DRAGON_MAX_HP
    dragon_charging = False
    dragon_angry = False
    turn = 0

    # 画面をもとにもどす
    dragon = document.querySelector("#dragon-sprite")
    dragon.classList.remove("angry")
    dragon.style.opacity = "1"
    document.querySelector("#dragon-name").textContent = "ドラゴン"
    hide("#result")
    show("#commands")
    set_buttons(False)
    update_screen()
    clear_log()

    # はじまりのメッセージ
    play_animation("#game", "shake")
    await say("ドラゴンが あらわれた！", "danger")
    await say("ドラゴン「ニンゲンよ、ここから先へは とおさんぞ！」", "talk")
    await say("コマンドを えらんでください。")
    set_buttons(True)


# ------------------------------------------
#  プログラムが読み込まれたら、スタートボタンを押せるようにする
# ------------------------------------------
start_button = document.querySelector("#start-btn")
start_button.textContent = "▶ ゲームスタート"
start_button.disabled = False
