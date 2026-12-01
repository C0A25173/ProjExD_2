import math
import os
import random
import sys
import time

import pygame as pg


WIDTH, HEIGHT = 1100, 650
KK_SCALE = 0.9  # こうかとん画像の拡大率
MV = 5  # こうかとんの1フレームあたりの移動量
DELTA = {  # 押下キーと移動量の対応辞書
    pg.K_UP: (0, -MV),
    pg.K_DOWN: (0, +MV),
    pg.K_LEFT: (-MV, 0),
    pg.K_RIGHT: (+MV, 0),
}
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def check_bound(obj_rct: pg.Rect) -> tuple[bool, bool]:
    """
    引数：こうかとんRectか爆弾Rect
    戻り値：タプル（横方向判定結果，縦方向判定結果）
    画面内ならTrue，画面外ならFalse
    """
    yoko, tate = True, True
    if obj_rct.left < 0 or WIDTH < obj_rct.right:  # 横方向判定
        yoko = False
    if obj_rct.top < 0 or HEIGHT < obj_rct.bottom:  # 縦方向判定
        tate = False
    return yoko, tate


def gameover(screen: pg.Surface) -> None:
    """
    ゲームオーバー画面を5秒間表示する
    引数：画面Surface
    戻り値：なし
    """
    black = pg.Surface((WIDTH, HEIGHT))
    pg.draw.rect(black, (0, 0, 0), (0, 0, WIDTH, HEIGHT))
    black.set_alpha(200)  # 半透明にする

    font = pg.font.Font(None, 80)
    txt = font.render("Game Over", True, (255, 255, 255))
    txt_rct = txt.get_rect(center=(WIDTH // 2, HEIGHT // 2))
    black.blit(txt, txt_rct)

    cry_img = pg.image.load("fig/8.png")  # 泣いているこうかとん
    black.blit(cry_img, cry_img.get_rect(midright=(txt_rct.left - 20, HEIGHT // 2)))
    black.blit(cry_img, cry_img.get_rect(midleft=(txt_rct.right + 20, HEIGHT // 2)))

    screen.blit(black, (0, 0))
    pg.display.update()
    time.sleep(5)


def init_bb_imgs() -> tuple[list[pg.Surface], list[int]]:
    """
    10段階の大きさの爆弾Surfaceリストと加速度リストを作成する
    戻り値：タプル（爆弾Surfaceのリスト，加速度のリスト）
    """
    bb_imgs = []
    for r in range(1, 11):
        bb_img = pg.Surface((20 * r, 20 * r))
        pg.draw.circle(bb_img, (255, 0, 0), (10 * r, 10 * r), 10 * r)
        bb_img.set_colorkey((0, 0, 0))
        bb_imgs.append(bb_img)
    bb_accs = [a for a in range(1, 11)]
    return bb_imgs, bb_accs


def get_kk_imgs() -> dict[tuple[int, int], pg.Surface]:
    """
    移動量タプルと，その向きに回転させたこうかとんSurfaceの辞書を作成する
    戻り値：移動量タプルをキー，こうかとんSurfaceを値とする辞書
    """
    kk_left = pg.image.load("fig/3.png")  # 元画像は左向き
    kk_right = pg.transform.flip(kk_left, True, False)  # 右向き
    return {
        (0, 0): pg.transform.rotozoom(kk_left, 0, KK_SCALE),  # キー押下なし
        (+MV, 0): pg.transform.rotozoom(kk_right, 0, KK_SCALE),  # 右
        (+MV, -MV): pg.transform.rotozoom(kk_right, 45, KK_SCALE),  # 右上
        (0, -MV): pg.transform.rotozoom(kk_right, 90, KK_SCALE),  # 上
        (-MV, -MV): pg.transform.rotozoom(kk_left, -45, KK_SCALE),  # 左上
        (-MV, 0): pg.transform.rotozoom(kk_left, 0, KK_SCALE),  # 左
        (-MV, +MV): pg.transform.rotozoom(kk_left, 45, KK_SCALE),  # 左下
        (0, +MV): pg.transform.rotozoom(kk_right, -90, KK_SCALE),  # 下
        (+MV, +MV): pg.transform.rotozoom(kk_right, -45, KK_SCALE),  # 右下
    }


def calc_orientation(org: pg.Rect, dst: pg.Rect,
                     current_xy: tuple[float, float]) -> tuple[float, float]:
    """
    orgからdstへ向かう，ノルム√50の方向ベクトルを求める
    引数：爆弾Rect，こうかとんRect，現在の移動方向
    戻り値：移動方向ベクトル（距離300未満なら慣性として現在の方向）
    """
    dx = dst.centerx - org.centerx
    dy = dst.centery - org.centery
    norm = math.sqrt(dx ** 2 + dy ** 2)
    if norm < 300:  # 近すぎる場合は慣性で移動
        return current_xy
    scale = math.sqrt(50) / norm
    return dx * scale, dy * scale


def main() -> None:
    """
    ゲームのメイン処理
    初期化を行い，ゲームループを実行する
    """
    pg.display.set_caption("逃げろ！こうかとん")
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    bg_img = pg.image.load("fig/pg_bg.jpg")
    kk_imgs = get_kk_imgs()
    kk_img = kk_imgs[(0, 0)]
    kk_rct = kk_img.get_rect()
    kk_rct.center = 300, 200

    bb_imgs, bb_accs = init_bb_imgs()
    bb_img = bb_imgs[0]
    bb_rct = bb_img.get_rect()
    bb_rct.center = random.randint(0, WIDTH), random.randint(0, HEIGHT)
    vx, vy = +5, +5  # 爆弾の速度

    clock = pg.time.Clock()
    tmr = 0
    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return
        if kk_rct.colliderect(bb_rct):  # こうかとんと爆弾の衝突判定
            gameover(screen)
            return
        screen.blit(bg_img, [0, 0])

        key_lst = pg.key.get_pressed()
        sum_mv = [0, 0]
        for key, mv in DELTA.items():
            if key_lst[key]:
                sum_mv[0] += mv[0]
                sum_mv[1] += mv[1]
        kk_rct.move_ip(sum_mv)
        if check_bound(kk_rct) != (True, True):  # 画面外なら元に戻す
            kk_rct.move_ip(-sum_mv[0], -sum_mv[1])
        kk_img = kk_imgs[tuple(sum_mv)]  # 移動方向に応じた画像
        screen.blit(kk_img, kk_rct)

        stage = min(tmr // 500, 9)  # 10秒ごとに段階を上げる
        bb_img = bb_imgs[stage]
        center = bb_rct.center
        bb_rct.width = bb_img.get_rect().width
        bb_rct.height = bb_img.get_rect().height
        bb_rct.center = center
        bb_rct.clamp_ip(screen.get_rect())  # 拡大で画面外にはみ出さないようにする

        vx, vy = calc_orientation(bb_rct, kk_rct, (vx, vy))  # こうかとんに向かう
        avx, avy = vx * bb_accs[stage], vy * bb_accs[stage]
        bb_rct.move_ip(avx, avy)
        yoko, tate = check_bound(bb_rct)
        if not yoko:  # 横方向にはみ出たら反転
            vx *= -1
        if not tate:  # 縦方向にはみ出たら反転
            vy *= -1
        screen.blit(bb_img, bb_rct)

        pg.display.update()
        tmr += 1
        clock.tick(50)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()