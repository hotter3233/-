import tkinter as tk
from tkinter import filedialog, messagebox
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import undetected_chromedriver as uc
import time
import os
import threading
import winreg # 💡 (추가) 내 컴퓨터의 크롬 버전을 확인하기 위한 윈도우 기본 도구

# ==========================================
# 🌟 데이터 추출 위치 설정 🌟
# ==========================================
SELECTOR_MEMBER_LINK = '.guild-member-items a'
XPATH_POWER = '//*[@id="root"]/div[1]/div[2]/div[1]/div[3]/div[4]/div[1]/span'
XPATH_ITEM_LEVEL = '//*[@id="root"]/div[1]/div[2]/div[1]/div[3]/div[4]/div[2]/span'
XPATH_JOB = '//*[@id="root"]/div[1]/div[2]/div[1]/div[2]/div[1]/img'
# ==========================================

# 💡 (추가) 내 크롬 버전을 자동으로 찾아내는 마법의 함수
def get_chrome_major_version():
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Google\Chrome\BLBeacon")
        version, _ = winreg.QueryValueEx(key, "version")
        return int(version.split('.')[0])
    except:
        return None

def run_crawler(output_dir, old_filepath):
    try:
        log_msg("🌐 크롬 브라우저를 실행합니다. (⚡초고속 모드)")
        
        options = uc.ChromeOptions()
        options.page_load_strategy = 'eager' 
        
        # 💡 (변경) 크롬 버전을 확인하고 그 버전에 맞는 조종기를 알아서 가져옵니다!
        my_chrome_ver = get_chrome_major_version()
        if my_chrome_ver:
            log_msg(f"✅ 내 컴퓨터의 크롬 버전을 감지했습니다: {my_chrome_ver} 버전")
            driver = uc.Chrome(options=options, version_main=my_chrome_ver)
        else:
            driver = uc.Chrome(options=options)
        
        # --- 1단계: 로그인 및 명단 추출 ---
        log_msg("👉 플레이엔씨 레기온 페이지로 이동합니다...")
        driver.get("https://aion2.plaync.com/ko-kr/my/guild/member")
        
        msg_result = messagebox.askokcancel(
            "로그인 대기중 ⏳", 
            "크롬 창에서 로그인을 완료해주세요.\n\n화면에 [레기온 인원] 명단이 보이면\n아래 [확인] 버튼을 눌러주세요!"
        )
        
        if not msg_result:
            log_msg("❌ 작업이 취소되었습니다.")
            driver.quit()
            btn_start.config(state=tk.NORMAL)
            return

        log_msg("👻 크롬 창을 숨기고 백그라운드에서 조용히 작업을 진행합니다...")
        driver.minimize_window()

        log_msg("👥 레기온 명단과 프로필 링크를 추출합니다...")
        
        elements = driver.find_elements(By.CSS_SELECTOR, SELECTOR_MEMBER_LINK)
        member_list = []
        
        for elem in elements:
            raw_text = elem.text.strip()
            if not raw_text:
                continue
                
            name = raw_text.replace('\n', ' ').split()[0]
            raw_url = elem.get_attribute('href')
            link = ""
            
            if raw_url and '/profile/character/' in raw_url:
                try:
                    char_id = raw_url.split('/profile/character/')[1].split('/board')[0]
                    link = f"https://aion2.plaync.com/ko-kr/characters/{char_id}"
                except:
                    link = raw_url
            else:
                link = raw_url
                
            if name and link: 
                member_list.append({'name': name, 'url': link})
                
        if len(member_list) == 0:
            log_msg("❌ 데이터를 찾지 못했습니다. SELECTOR_MEMBER_LINK 값을 확인해주세요!")
            driver.quit()
            btn_start.config(state=tk.NORMAL)
            return
            
        log_msg(f"✅ 총 {len(member_list)}명의 명단 확보 완료! 전투 정보실로 검색을 시작합니다.")

        # --- 2단계: 캐릭터 정보실 크롤링 ---
        result_list = []
        
        for member in member_list:
            nickname = member['name']
            profile_url = member['url']
            
            log_msg(f"[{nickname}] 공식 정보실 검색 중...")
            driver.get(profile_url)
            
            try:
                # 직업 가져오기
                try:
                    elem_job = WebDriverWait(driver, 5).until(
                        EC.presence_of_element_located((By.XPATH, XPATH_JOB))
                    )
                    img_src = elem_job.get_attribute('src').lower()
                    
                    if 'templar' in img_src: job_text = '수호성'
                    elif 'gladiator' in img_src: job_text = '검성'
                    elif 'ranger' in img_src: job_text = '궁성'
                    elif 'assassin' in img_src: job_text = '살성'
                    elif 'cleric' in img_src: job_text = '치유성'
                    elif 'chanter' in img_src: job_text = '호법성'
                    elif 'sorcerer' in img_src: job_text = '마도성'
                    elif 'elementalist' in img_src: job_text = '정령성'
                    else: job_text = '기타직업'
                except: 
                    job_text = "직업 확인 불가"
                    
                # 전투력 가져오기
                try:
                    elem_power = WebDriverWait(driver, 3).until(
                        EC.presence_of_element_located((By.XPATH, XPATH_POWER))
                    )
                    power_text = elem_power.text.strip()
                except: 
                    power_text = "전투력 확인 불가"
                    
                # 아이템 레벨 가져오기
                try:
                    elem_item_level = WebDriverWait(driver, 3).until(
                        EC.presence_of_element_located((By.XPATH, XPATH_ITEM_LEVEL))
                    )
                    item_level_text = elem_item_level.text.strip()
                except: 
                    item_level_text = "레벨 확인 불가"
                    
                log_msg(f"  👉 결과: 직업({job_text}) / 전투력({power_text}) / 아이템레벨({item_level_text})")
                
                result_list.append({
                    '닉네임': nickname, 
                    '직업': job_text,
                    '전투력': power_text,
                    '아이템레벨': item_level_text
                })
                
            except Exception as e:
                log_msg(f"  ❌ [{nickname}] 검색 실패")
                result_list.append({'닉네임': nickname, '직업': '오류', '전투력': '오류', '아이템레벨': '오류'})

        driver.quit()
        
        # --- 3단계: 결과 데이터프레임 생성 ---
        result_df = pd.DataFrame(result_list)
        
        # 이전 엑셀 파일이 있으면 데이터 비교하기
        if old_filepath and os.path.exists(old_filepath):
            try:
                log_msg("📊 이전 데이터를 불러와 상승치를 계산합니다...")
                old_df = pd.read_excel(old_filepath)
                
                old_power_dict = {}
                old_level_dict = {}
                
                # 이전 데이터에서 닉네임별로 숫자만 파싱해서 딕셔너리에 저장
                if '닉네임' in old_df.columns:
                    for _, row in old_df.iterrows():
                        name = row['닉네임']
                        if '전투력' in old_df.columns:
                            try:
                                old_power_dict[name] = int(''.join(filter(str.isdigit, str(row['전투력']))))
                            except: pass
                        if '아이템레벨' in old_df.columns:
                            try:
                                old_level_dict[name] = int(''.join(filter(str.isdigit, str(row['아이템레벨']))))
                            except: pass

                power_diff_list = []
                level_diff_list = []

                # 현재 검색된 데이터와 1:1 비교
                for _, row in result_df.iterrows():
                    name = row['닉네임']
                    
                    # 전투력 비교
                    try:
                        new_p = int(''.join(filter(str.isdigit, str(row['전투력']))))
                        if name in old_power_dict:
                            diff = new_p - old_power_dict[name]
                            if diff > 0: power_diff_list.append(f"▲ {diff:,}")
                            elif diff < 0: power_diff_list.append(f"▼ {abs(diff):,}")
                            else: power_diff_list.append("-")
                        else:
                            power_diff_list.append("신규")
                    except: power_diff_list.append("-")

                    # 아이템레벨 비교
                    try:
                        new_l = int(''.join(filter(str.isdigit, str(row['아이템레벨']))))
                        if name in old_level_dict:
                            diff = new_l - old_level_dict[name]
                            if diff > 0: level_diff_list.append(f"▲ {diff:,}")
                            elif diff < 0: level_diff_list.append(f"▼ {abs(diff):,}")
                            else: level_diff_list.append("-")
                        else:
                            level_diff_list.append("신규")
                    except: level_diff_list.append("-")

                result_df['전투력 상승'] = power_diff_list
                result_df['아이템레벨 상승'] = level_diff_list
                
                # 보기 좋게 엑셀 열 순서 재배치
                result_df = result_df[['닉네임', '직업', '전투력', '전투력 상승', '아이템레벨', '아이템레벨 상승']]
                log_msg("✅ 상승치 계산 완료!")
            except Exception as e:
                log_msg(f"⚠️ 이전 데이터 비교 중 오류 발생 (계산 생략): {e}")

        # --- 4단계: 내림차순 정렬 및 엑셀 저장 ---
        output_filepath = os.path.join(output_dir, '레기온_공식전투력_결과.xlsx')
        
        result_df['정렬용_전투력'] = pd.to_numeric(result_df['전투력'].astype(str).str.replace(r'[^0-9]', '', regex=True), errors='coerce')
        result_df = result_df.sort_values(by='정렬용_전투력', ascending=False, na_position='last')
        result_df = result_df.drop(columns=['정렬용_전투력'])

        result_df.to_excel(output_filepath, index=False)
        
        log_msg(f"🎉 모든 작업 완료! 저장 위치: {output_filepath}")
        messagebox.showinfo("완료", "레기온인원 검색 및 정렬이 모두 성공적으로 완료되었습니다!")

    except Exception as e:
        log_msg(f"❌ 오류 발생: {str(e)}")
        messagebox.showerror("오류", f"작업 중 오류가 발생했습니다.\n{str(e)}")
        
    finally:
        btn_start.config(state=tk.NORMAL)

# --- UI 관련 기능 ---
def select_output_dir():
    dirpath = filedialog.askdirectory(title="결과 저장 폴더 선택")
    if dirpath: output_var.set(dirpath)

def select_old_file():
    filepath = filedialog.askopenfilename(title="이전 엑셀 파일 선택", filetypes=[("Excel files", "*.xlsx")])
    if filepath: old_file_var.set(filepath)

def start_process():
    output_dir = output_var.get()
    old_filepath = old_file_var.get()
    
    if not output_dir:
        messagebox.showwarning("경고", "결과를 저장할 폴더를 지정해주세요.")
        return
        
    btn_start.config(state=tk.DISABLED)
    text_log.delete(1.0, tk.END)
    threading.Thread(target=run_crawler, args=(output_dir, old_filepath), daemon=True).start()

def log_msg(msg):
    text_log.insert(tk.END, msg + "\n")
    text_log.see(tk.END)

# --- 메인 창(Window) 그리기 ---
root = tk.Tk()
root.title("아이온2 레기온 전투력 & 상승치 기록기")
root.geometry("600x450")

output_var = tk.StringVar()
old_file_var = tk.StringVar()

tk.Label(root, text="💡 [공식 홈페이지] 로그인 후 투력 및 아이템 레벨을 추출합니다.", fg="blue", font=("맑은 고딕", 10, "bold")).pack(pady=10)

# 이전 엑셀 파일 선택 프레임
frame_old = tk.Frame(root)
frame_old.pack(pady=5, padx=10, fill='x')
tk.Label(frame_old, text="비교할 이전 엑셀 (선택):").pack(side='left')
tk.Entry(frame_old, textvariable=old_file_var, width=35, state='readonly').pack(side='left', padx=5)
tk.Button(frame_old, text="파일 찾기", command=select_old_file).pack(side='left')

# 결과 저장 폴더 선택 프레임
frame_output = tk.Frame(root)
frame_output.pack(pady=5, padx=10, fill='x')
tk.Label(frame_output, text="결과 저장할 폴더 (필수):").pack(side='left')
tk.Entry(frame_output, textvariable=output_var, width=35, state='readonly').pack(side='left', padx=5)
tk.Button(frame_output, text="폴더 지정", command=select_output_dir).pack(side='left')

btn_start = tk.Button(root, text="🚀 공식홈페이지 검색 시작", command=start_process, bg="lightblue", font=("맑은 고딕", 12, "bold"))
btn_start.pack(pady=10, fill='x', padx=50)

text_log = tk.Text(root, height=13, width=75)
text_log.pack(pady=5, padx=10)

root.mainloop()
