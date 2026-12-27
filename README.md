# Universal Utility Patches (Morphe)

ชุดแพตช์ universal สำหรับ **Morphe Manager**  
ครอบคลุม Disable Dialog / Disable Toast / Disable Dialog & Toast / Remove Ads

> **คำเตือน**  
> แพตช์แบบ universal โดยเฉพาะ Remove Ads อาจทำให้บางแอปพังหรือพฤติกรรมเปลี่ยน  
> แนะนำให้ใช้ **Expert mode** เลือกทีละแพตช์ แล้วทดสอบ APK แต่ละตัว

---

## แพตช์ที่มี

| ชื่อ | คำอธิบาย | ค่าเริ่มต้น |
|------|----------|-------------|
| **Disable Dialog** | nop ทุก `Dialog.show()` | ปิด |
| **Disable Toast** | nop ทุก `Toast.show()` | ปิด |
| **Disable Dialog & Toast** | รวมสองอันด้านบน | ปิด |
| **Remove Ads** | แทนที่ AdMob unit id + domain โฆษณาที่พบบ่อย + nop call site หลักของ AdMob / FAN | ปิด |

เทียบเคียงกับ regex Smali เดิม:

- Disable Dialog / Toast → `matchAllMethodIndicesForEach` + `replaceInstruction(..., "nop")`
- Remove Ads regex 4–5 → `replaceStrings`
- Remove Ads regex 3 / 6 (บางส่วน) → nop บน methodCall ที่ระบุชัด + fallback ตามชื่อเมธอดในคลาสที่ดูเป็น ad SDK

Regex แบบกว้างมาก (ลบทั้ง method body, comment ทั้งบล็อก) **ไม่ได้พอร์ตตรง ๆ** เพราะเสี่ยงพัง bytecode และแอปจำนวนมาก

---

## ความต้องการก่อน build

1. **JDK 17+**
2. **Android SDK** (ตั้ง `sdk.dir` ใน `local.properties`)
3. **GitHub token** ที่มีสิทธิ์อ่านแพ็กเกจจาก `MorpheApp/registry`  
   - สร้าง PAT ที่ https://github.com/settings/tokens  
   - ใส่ใน `~/.gradle/gradle.properties` หรือ environment:

```properties
gpr.user=YOUR_GITHUB_USERNAME
gpr.key=YOUR_GITHUB_PAT
```

หรือ:

```bash
export GITHUB_ACTOR=YOUR_GITHUB_USERNAME
export GITHUB_TOKEN=YOUR_GITHUB_PAT
```

---

## วิธี build

```bash
# clone / คัดลอกโฟลเดอร์นี้ไปเครื่องคุณ
cd morphe-universal-patches

# สร้าง local.properties (ตัวอย่าง)
echo "sdk.dir=/path/to/Android/Sdk" > local.properties

# build ไฟล์ .mpp
./gradlew :patches:buildAndroid
```

ไฟล์ผลลัพธ์อยู่ที่:

```
patches/build/libs/patches-*.mpp
```

(ถ้ายังไม่มี `gradlew` ให้คัดลอกจาก [morphe-patches-template](https://github.com/MorpheApp/morphe-patches-template) หรือรัน `gradle wrapper`)

---

## นำไปใช้ใน Morphe Manager (Android)

1. คัดลอกไฟล์ `.mpp` ไปที่เครื่อง เช่น `/sdcard/Download/` หรือ `/sdcard/Download/Backup/`
2. เปิด **Morphe Manager** → **Sources** → **Add** → เลือก **Local** → เลือกไฟล์ `.mpp`
3. เปิด **Expert mode** (Settings)
4. เลือกแอป → เลือกแพตช์ที่ต้องการ → Patch

หรือใช้ adb:

```bash
adb push patches-1.0.0.mpp /sdcard/Download/Backup/universal-patches.mpp
```

จากนั้นเปิดไฟล์จาก file manager (Morphe รองรับเปิด `.mpp` โดยตรง)

---

## โครงสร้างโปรเจกต์

```
morphe-universal-patches/
├── settings.gradle.kts
├── build.gradle.kts
├── gradle.properties
├── extensions/proguard-rules.pro
├── patches/
│   ├── build.gradle.kts
│   └── src/main/kotlin/app/universal/patches/
│       ├── misc/
│       │   ├── DisableDialogPatch.kt
│       │   ├── DisableToastPatch.kt
│       │   └── DisableDialogAndToastPatch.kt
│       └── ads/
│           └── RemoveAdsPatch.kt
└── README.md
```

---

## ขยายแพตช์ต่อ

- เพิ่ม methodCall ใน `RemoveAdsPatch.kt` ตาม SDK ที่เจอในแอปเป้าหมาย
- แยกแพตช์เฉพาะแอปด้วย `compatibleWith(Compatibility(...))` เมื่อรู้ package + version
- ดูเอกสาร API: https://github.com/MorpheApp/morphe-patcher/blob/main/docs/4_apis.md  
  และ template: https://github.com/MorpheApp/morphe-patches-template

---

## License

GPLv3 (ตามแนวทาง Morphe patches)


---

## Automation

The repository includes GitHub Actions workflows on the `automation/setup` branch:

- **Build**: builds `.mpp` on pushes, pull requests to `main`, and manual runs.
- **Release**: publishes the built `.mpp` as a GitHub Release only after a successful push build on `main`.
- **Backup**: stores a source snapshot as a workflow artifact (90-day retention).
- **Upstream sync**: checks `MorpheApp/morphe-patches-template` weekly and on demand using a recorded upstream baseline and a three-way content merge. Local-only customizations are preserved; non-overlapping edits can merge; overlapping edits stop the entire sync and create an issue. Changes and baseline advancement are proposed through a pull request. No automatic merge or force-push is performed.
- **Upstream baseline**: `.github/upstream-baseline.json` records the template commit from which synchronization starts. It is a synchronization checkpoint, not a claim that this repository was forked from that commit. The baseline advances only in the generated sync PR after a conflict-free plan.
- **Conflict protection**: upstream updates are reviewed as a PR; existing local changes are not overwritten silently.

### Local auto-push (Termux / desktop)

After cloning the repository, run:

```bash
bash scripts/install-hooks.sh
```

The optional Git post-commit hook attempts to push commits from feature branches. It skips `main`. For a manual safe sync, run:

```bash
bash scripts/auto-push.sh
```

The helper refuses to push staged local SDK/signing files and common token/private-key patterns. Keep credentials in your local Gradle properties or GitHub Actions Secrets, never in tracked files.

### Workflow controls

Open the repository's **Actions** tab:
- Run **Build and Release Morphe Bundle** to build manually.
- Run **Upstream Sync Dry Run** to test the baseline merge engine and preview upstream changes without repository writes.
- Run **Sync Morphe Template (Baseline)** to prepare a review PR with conflict-safe upstream changes.
- Review and merge the generated pull request only after checking the diff and build result.

GitHub Actions uses the repository-provided `GITHUB_TOKEN`; no personal access token is required for these workflows.

<!-- CI Push-to-Main Release Test -->
