import streamlit as st
import pandas as pd
import numpy as np
import random
import itertools
from collections import defaultdict

st.set_page_config(page_title="🏰 Полигон Last Asylum", layout="wide")

# ═══════════════════════════════════════════════════════════════
# РАЗДЕЛ 1: ДАННЫЕ (заглушки под реальные таблицы из игры)
# ═══════════════════════════════════════════════════════════════

heroes_db = {
    "Артур":   {"role":"TANK","base_hp":1000,"base_atk":150,"base_def":200,"faction":"Warrior"},
    "Харпер":  {"role":"TANK","base_hp":950, "base_atk":175,"base_def":190,"faction":"Warrior"},
    "Зоя":     {"role":"DPS", "base_hp":500, "base_atk":450,"base_def":50, "faction":"Sorcerer"},
    "Марлена": {"role":"DPS", "base_hp":480, "base_atk":420,"base_def":60, "faction":"Ranger"},
    "Призрак": {"role":"DPS", "base_hp":420, "base_atk":480,"base_def":40, "faction":"Sorcerer"},
    "Селлия":  {"role":"SUP", "base_hp":550, "base_atk":120,"base_def":75, "faction":"Ranger"},
    "Люциус":  {"role":"DPS", "base_hp":460, "base_atk":440,"base_def":55, "faction":"Sorcerer"},
}

level_mult = {1:1.0, 20:1.5, 40:2.2, 60:3.0, 80:4.0}
star_mult  = {0:1.0, 2:1.1, 4:1.25, 6:1.5, 8:1.8, 10:2.2}

gear_db = {
    "Меч новичка":      {"atk":50, "hp":0,  "def":0},
    "Меч воина":        {"atk":150,"hp":0,  "def":0},
    "Броня новичка":    {"atk":0,  "hp":100,"def":50},
    "Броня стража":     {"atk":0,  "hp":300,"def":150},
    "Сапоги новичка":   {"atk":0,  "hp":50, "def":30},
    "Сапоги ветра":     {"atk":0,  "hp":150,"def":80},
    "Перчатки новичка": {"atk":30, "hp":50, "def":20},
    "Перчатки силы":    {"atk":100,"hp":150,"def":50},
}

gear_level_mult = {1:1.0, 10:1.5, 20:2.0, 30:2.7, 40:3.5}
gear_star_mult  = {0:1.0, 1:1.1, 2:1.25, 3:1.4, 4:1.6, 5:2.0}

hero_names = list(heroes_db.keys())
gear_names = ["—"] + list(gear_db.keys())

# ═══════════════════════════════════════════════════════════════
# РАЗДЕЛ 2: ЛОГИКА
# ═══════════════════════════════════════════════════════════════

def get_mult(value, table):
    for k in sorted(table, reverse=True):
        if value >= k: return table[k]
    return table[min(table)]

def build_hero(name, level, stars, gear_list):
    """Собирает карточку героя с учётом уровня, звёзд и снаряжения."""
    b = heroes_db[name]
    m = get_mult(level, level_mult) * get_mult(stars, star_mult)
    hp = b["base_hp"] * m
    atk = b["base_atk"] * m
    df_ = b["base_def"] * m
    for g_name, g_lvl, g_st in gear_list:
        if g_name == "—": continue
        g = gear_db[g_name]
        gm = get_mult(g_lvl, gear_level_mult) * get_mult(g_st, gear_star_mult)
        hp += g["hp"] * gm
        atk += g["atk"] * gm
        df_ += g["def"] * gm
    return {"name":name, "role":b["role"], "faction":b["faction"],
            "hp":int(hp), "atk":int(atk), "def":int(df_)}

def simulate(cards_a, cards_b, collect_targets=False):
    """Один бой. Возвращает победителя, длительность, урон и (опционально) матрицу целей."""
    a, b = [dict(c) for c in cards_a], [dict(c) for c in cards_b]
    dmg_log = defaultdict(float)
    tgt_log = defaultdict(lambda: defaultdict(float)) if collect_targets else None
    turn = 0
    while turn < 50:
        if not any(h["hp"]>0 for h in a) or not any(h["hp"]>0 for h in b): break
        for atk in [h for h in a if h["hp"]>0]:
            targets = [h for h in b if h["hp"]>0]
            if not targets: break
            tanks = [h for h in targets if h["role"]=="TANK"]
            t = random.choice(tanks) if tanks else min(targets, key=lambda x:x["hp"])
            d = max(atk["atk"] - t["def"]*0.5, atk["atk"]*0.15)
            if random.random() < 0.1: d *= 1.5
            t["hp"] -= d
            dmg_log[atk["name"]] += d
            if collect_targets: tgt_log[atk["name"]][t["name"]] += d
        for atk in [h for h in b if h["hp"]>0]:
            targets = [h for h in a if h["hp"]>0]
            if not targets: break
            tanks = [h for h in targets if h["role"]=="TANK"]
            t = random.choice(tanks) if tanks else min(targets, key=lambda x:x["hp"])
            d = max(atk["atk"] - t["def"]*0.5, atk["atk"]*0.15)
            if random.random() < 0.1: d *= 1.5
            t["hp"] -= d
            dmg_log[atk["name"]] += d
            if collect_targets: tgt_log[atk["name"]][t["name"]] += d
        turn += 1
    aa = sum(1 for h in a if h["hp"]>0)
    ab = sum(1 for h in b if h["hp"]>0)
    if aa > ab: w = "A"
    elif ab > aa: w = "B"
    else:
        ha = sum(h["hp"] for h in a if h["hp"]>0)
        hb = sum(h["hp"] for h in b if h["hp"]>0)
        w = "A" if ha>hb else ("B" if hb>ha else "Draw")
    return w, turn, dmg_log, tgt_log, aa, ab

def run_tournament(level, stars, gear_preset, num_battles):
    """Режим 1: Царь горы с полной аналитикой."""
    cards = {n: build_hero(n, level, stars, gear_preset) for n in hero_names}
    teams = list(itertools.combinations(hero_names, 5))
    stats = {t: {"wins":0,"battles":0,"turns":0,"clean":0,"alive":0,
                 "dmg":defaultdict(float),"history":[]} for t in teams}
    pair_n = defaultdict(int)
    pair_w = defaultdict(int)

    for _ in range(int(num_battles)):
        ta, tb = random.sample(teams, 2)
        w, turns, dmg, _, aa, ab = simulate([cards[n] for n in ta], [cards[n] for n in tb])
        for team, alive in ((ta,aa),(tb,ab)):
            s = stats[team]
            s["battles"] += 1; s["turns"] += turns; s["alive"] += alive
            for n in team: s["dmg"][n] += dmg.get(n, 0)
            for p in itertools.combinations(team, 2): pair_n[p] += 1
        if w == "A":
            stats[ta]["wins"] += 1
            if aa == 5: stats[ta]["clean"] += 1
            stats[ta]["history"].append(1); stats[tb]["history"].append(0)
            for p in itertools.combinations(ta, 2): pair_w[p] += 1
        elif w == "B":
            stats[tb]["wins"] += 1
            if ab == 5: stats[tb]["clean"] += 1
            stats[tb]["history"].append(1); stats[ta]["history"].append(0)
            for p in itertools.combinations(tb, 2): pair_w[p] += 1
        else:
            stats[ta]["history"].append(0.5); stats[tb]["history"].append(0.5)

    rows = []
    for team, s in stats.items():
        if s["battles"] == 0: continue
        wr = s["wins"] / s["battles"] * 100
        avg_turns = s["turns"] / s["battles"]
        avg_alive = s["alive"] / s["battles"]
        clean_pct = s["clean"] / s["battles"] * 100
        total_dmg = sum(s["dmg"].values()) or 1
        mvp = max(s["dmg"].items(), key=lambda x:x[1]) if s["dmg"] else ("—",0)
        mvp_share = mvp[1] / total_dmg * 100
        power = sum(cards[n]["hp"] + cards[n]["atk"]*5 + cards[n]["def"]*3 for n in team)
        rows.append({"Состав":", ".join(team), "Боёв":s["battles"],
                     "Винрейт (%)":round(wr,1), "Ср. ходов":round(avg_turns,1),
                     "Ср. выживших":round(avg_alive,2), "Всухую (%)":round(clean_pct,1),
                     "Σ статов":int(power), "MVP":mvp[0], "Доля MVP (%)":round(mvp_share,1)})
    df = pd.DataFrame(rows)
    df["_r_pow"] = df["Σ статов"].rank(ascending=False)
    df["_r_wr"]  = df["Винрейт (%)"].rank(ascending=False)
    df["Overperf."] = (df["_r_pow"] - df["_r_wr"]).astype(int)
    df = df.drop(columns=["_r_pow","_r_wr"]).sort_values("Винрейт (%)", ascending=False)

    # Тепловая карта пар
    mat = pd.DataFrame(np.nan, index=hero_names, columns=hero_names)
    for (h1,h2), n in pair_n.items():
        if n >= 5:
            wr = pair_w[(h1,h2)] / n * 100
            mat.loc[h1,h2] = wr; mat.loc[h2,h1] = wr

    per_team = int(num_battles)*2 / max(len(teams),1)
    info = (f"⏱ Отрядов: {len(teams)} | Боёв: {int(num_battles)} | "
            f"~{per_team:.0f} боёв на отряд\n")
    if per_team < 30:
        info += "⚠️ Мало боёв на отряд — винрейт шумный. Увеличь число боёв.\n"
    return df.head(10), mat, info

def run_sandbox(settings, num_battles):
    """Режим 2: Песочница с матрицей 'кто кого бил'."""
    ca = [build_hero(s["name"],s["level"],s["stars"],s["gear"]) for s in settings[:5]]
    cb = [build_hero(s["name"],s["level"],s["stars"],s["gear"]) for s in settings[5:]]
    wa=wb=dr=turns=0
    dmg = defaultdict(float)
    tgt = defaultdict(lambda: defaultdict(float))
    history = []
    for _ in range(int(num_battles)):
        w,t,d,tl,_,_ = simulate(ca, cb, collect_targets=True)
        turns += t
        if w=="A": wa+=1; history.append(1)
        elif w=="B": wb+=1; history.append(0)
        else: dr+=1; history.append(0.5)
        for n,v in d.items(): dmg[n]+=v
        for a_,ts in tl.items():
            for t_,v in ts.items(): tgt[a_][t_]+=v
    df = pd.DataFrame({"Отряд":["A","B","Ничья"],
        "Состав":[", ".join(s["name"] for s in settings[:5]),
                  ", ".join(s["name"] for s in settings[5:]), "—"],
        "Побед":[wa,wb,dr],
        "Винрейт (%)":[round(wa/int(num_battles)*100,1),
                       round(wb/int(num_battles)*100,1),
                       round(dr/int(num_battles)*100,1)]})
    names = [c["name"] for c in ca] + [c["name"] for c in cb]
    uniq = list(dict.fromkeys(names))
    m = pd.DataFrame(0.0, index=uniq, columns=uniq)
    for a_,ts in tgt.items():
        for t_,v in ts.items(): m.loc[a_,t_] += v
    return df, m, dmg, turns/int(num_battles)

# ═══════════════════════════════════════════════════════════════
# РАЗДЕЛ 3: ИНТЕРФЕЙС
# ═══════════════════════════════════════════════════════════════

st.title("🏰 Полигон Last Asylum")
st.subheader("Симулятор PvP-боёв")

tab1, tab2 = st.tabs(["👑 Царь горы", "🧪 Песочница"])

# ───────────────── РЕЖИМ 1: ЦАРЬ ГОРЫ ─────────────────
with tab1:
    st.markdown("### Общие настройки для всех героев")
    with st.form("mode1_form"):
        col1, col2, col3 = st.columns(3)
        with col1:
            level = st.slider("Уровень героев", 1, 80, 40)
        with col2:
            stars = st.slider("Звёзды героев", 0, 10, 4)
        with col3:
            num_battles = st.slider("Количество боёв", 500, 50000, 5000, 500)

        st.markdown("**Снаряжение (одинаковое для всех)**")
        gear_preset = []
        for slot, dflt in zip(["Меч","Броня","Сапоги","Перчатки"],
                              ["Меч воина","Броня стража","Сапоги ветра","Перчатки силы"]):
            c1, c2, c3 = st.columns(3)
            with c1:
                gn = st.selectbox(slot, gear_names, index=gear_names.index(dflt))
            with c2:
                gl = st.slider(f"Ур. {slot}", 1, 40, 20)
            with c3:
                gs = st.slider(f"★ {slot}", 0, 5, 2)
            gear_preset.append((gn, gl, gs))

        submitted = st.form_submit_button("⚔️ Запустить турнир", type="primary")

    if submitted:
        with st.spinner("Симуляция идёт..."):
            df, mat, info = run_tournament(level, stars, gear_preset, num_battles)

        st.success(f"✅ Готово! Уровень {level}, звёзды {stars}★")
        st.info(info)

        st.markdown("### 🏆 Топ-10 отрядов")
        st.dataframe(df, use_container_width=True)

        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button("📥 Скачать CSV", csv, "top_teams.csv", "text/csv")

        st.markdown("### 🔥 Тепловая карта синергии пар")
        st.markdown("Винрейт отрядов, содержащих пару героев, % (чем зеленее — тем сильнее связка)")
        fig, ax = plt.subplots(figsize=(10, 8))
        im = ax.imshow(mat.values, cmap='RdYlGn', vmin=0, vmax=100, aspect='auto')
        ax.set_xticks(range(len(hero_names))); ax.set_xticklabels(hero_names, rotation=45, ha='right')
        ax.set_yticks(range(len(hero_names))); ax.set_yticklabels(hero_names)
        for i in range(len(hero_names)):
            for j in range(len(hero_names)):
                v = mat.values[i,j]
                if not np.isnan(v):
                    ax.text(j, i, f"{v:.0f}", ha="center", va="center",
                            color="black" if 30 < v < 70 else "white", fontsize=9)
        plt.colorbar(im, ax=ax, label='Винрейт пары, %')
        plt.title("Синергия пар героев")
        st.pyplot(fig)

        st.markdown("### 📊 Расшифровка метрик")
        st.markdown("""
        - **Винрейт (%)** — процент побед отряда.
        - **Ср. ходов** — средняя длительность боя. Быстрая победа = стабильная.
        - **Ср. выживших** — сколько героев в среднем остаётся живыми после победы.
        - **Всухую (%)** — процент побед без потерь.
        - **Σ статов** — сумма базовой силы отряда (HP + ATK×5 + DEF×3).
        - **Overperf.** — разница между рангом по статам и рангом по винрейту.
          Положительное число = отряд играет ЛУЧШЕ, чем обещают статы (скрытая синергия).
          Отрицательное = отряд играет ХУЖЕ (герои мешают друг другу).
        - **MVP / Доля MVP** — кто нанёс больше всего урона в отряде.
        """)

# ───────────────── РЕЖИМ 2: ПЕСОЧНИЦА ─────────────────
with tab2:
    st.markdown("### Индивидуальная настройка каждого героя")

    settings = []
    for team_label, team_color in [("A","🔵"), ("B","🔴")]:
        st.markdown(f"#### {team_color} Отряд {team_label}")
        for i in range(5):
            with st.expander(f"{team_color} Герой {i+1}", expanded=(i==0)):
                c1, c2, c3 = st.columns(3)
                with c1:
                    name = st.selectbox("Герой", hero_names, key=f"{team_label}_{i}_name",
                                       index=i % len(hero_names))
                with c2:
                    level = st.slider("Уровень", 1, 80, 40, key=f"{team_label}_{i}_lvl")
                with c3:
                    stars = st.slider("Звёзды", 0, 10, 4, key=f"{team_label}_{i}_star")

                st.markdown("**Снаряжение:**")
                gear = []
                for slot in ["Меч","Броня","Сапоги","Перчатки"]:
                    c1, c2, c3 = st.columns(3)
                    with c1:
                        gn = st.selectbox(slot, gear_names, key=f"{team_label}_{i}_{slot}_g",
                                         index=0)
                    with c2:
                        gl = st.slider(f"Ур.", 1, 40, 1, key=f"{team_label}_{i}_{slot}_l")
                    with c3:
                        gs = st.slider(f"★", 0, 5, 0, key=f"{team_label}_{i}_{slot}_s")
                    gear.append((gn, gl, gs))
                settings.append({"name":name, "level":level, "stars":stars, "gear":gear})

    num_battles = st.slider("Количество боёв", 100, 10000, 1000, 100)

    if st.button("⚔️ Симулировать бой", type="primary"):
        with st.spinner("Симуляция идёт..."):
            df, mat, dmg, avg_turns = run_sandbox(settings, num_battles)

        st.success(f"✅ {int(num_battles)} боёв | средняя длительность: {avg_turns:.1f} ходов")

        wa = df.loc[df["Отряд"]=="A","Побед"].values[0]
        wb = df.loc[df["Отряд"]=="B","Побед"].values[0]
        if wa > wb:
            st.info(f"👉 Отряд A сильнее ({df.loc[df['Отряд']=='A','Винрейт (%)'].values[0]}%)")
        elif wb > wa:
            st.info(f"👉 Отряд B сильнее ({df.loc[df['Отряд']=='B','Винрейт (%)'].values[0]}%)")
        else:
            st.info("👉 Отряды равны")

        st.markdown("### 📈 Статистика")
        st.dataframe(df, use_container_width=True)

        st.markdown("### 🏅 Распределение урона")
        total = sum(dmg.values()) or 1
        dmg_rows = [{"Герой":n, "Урон":int(v), "Доля (%)":round(v/total*100,1)}
                    for n,v in sorted(dmg.items(), key=lambda x:-x[1])]
        st.dataframe(pd.DataFrame(dmg_rows), use_container_width=True)

        st.markdown("### 🎯 Матрица 'кто кого бил' (суммарный урон)")
        st.markdown("Строки — кто бил, столбцы — кого бил. Чем темнее — тем больше урона.")
        
        target_data = []
        for attacker in mat.index:
            for target in mat.columns:
                v = mat.loc[attacker, target]
                if v > 0:
                    target_data.append({"Атакующий": attacker, "Цель": target, "Урон": int(v)})
        
        if target_data:
            target_df = pd.DataFrame(target_data)
            max_dmg = target_df["Урон"].max()
            chart2 = alt.Chart(target_df).mark_rect().encode(
                x=alt.X("Атакующий:O", title=""),
                y=alt.Y("Цель:O", title=""),
                color=alt.Color("Урон:Q", scale=alt.Scale(scheme="blues"),
                               legend=alt.Legend(title="Суммарный урон")),
                tooltip=["Атакующий", "Цель", "Урон"]
            ).properties(width=500, height=400, title="Кто кого бил")
            
            text2 = alt.Chart(target_df).mark_text(fontSize=9).encode(
                x="Атакующий:O",
                y="Цель:O",
                text=alt.Text("Урон:Q", format="d"),
                color=alt.condition(
                    alt.datum.Урон > max_dmg * 0.5,
                    alt.value("white"),
                    alt.value("black")
                )
            )
            st.altair_chart(chart2 + text2, use_container_width=True)
        else:
            st.info("Недостаточно данных для матрицы")
