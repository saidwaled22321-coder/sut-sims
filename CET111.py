# =========================================================
#  Student Information Management System
#  CET111 - Introduction to Computer Programming
#  تطبيق Streamlit: 3 مستخدمين (Registrar - Student - Doctor)
# =========================================================
import json
import os
import streamlit as st

st.set_page_config(page_title="Student Information Management System", page_icon="🎓")

# ---------------------------------------------------------
# 1) الثوابت (Constants)
# ---------------------------------------------------------
DATA_FILE = "data.json"          # الملف اللي بنحفظ فيه كل البيانات
REGISTRAR_USER = "admin"     # يوزر شؤون الطلاب (ثابت)
REGISTRAR_PASS = "sut1122@@"  # باسورد شؤون الطلاب (ثابت وقوي)
ROLES = ("Registrar", "Student", "Doctor")   # Tuple: القيم دي مش هتتغير
WEAK_WORDS = ("password", "admin", "qwerty", "123456", "abcdef")   # كلمات سهلة التخمين
LEET_MAP = str.maketrans("0134@$5!", "oieaassi")   # بنكشف الحيل زي p@ssw0rd
PASSWORD_HINT = "At least 8 characters: uppercase, lowercase, a digit and a special character (@ # $ !)."
LEVELS = (1, 2, 3, 4)            # الفرقة / الليفيل
MAJORS = (                       # التخصصات (تقدر تعدل فيها زي ما تحب)
    "General",
    "Computer Science",
    "Information Systems",
    "Artificial Intelligence",
    "Cyber Security",
)


# ---------------------------------------------------------
# 2) التعامل مع الملف (File Handling - Lecture 10)
# شكل البيانات في الملف:
# {
#   "students": { "2026001": {"name":..., "password":..., "phone":..., "email":...,
#                             "level": 1, "major": "General", "grades": {"Math": 90}} },
#   "doctors":  { "dr@mail.com": {"name":..., "password":...} }
# }
# ---------------------------------------------------------
def load_data():
    # لو الملف موجود نقراه، لو مش موجود نرجع بيانات فاضية
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = {"students": {}, "doctors": {}}

    # طلاب قدام (اتسجلوا قبل ما نضيف level و major) ناخد لهم قيم افتراضية
    for sid, info in data["students"].items():
        info.setdefault("level", LEVELS[0])
        info.setdefault("major", MAJORS[0])
        info.setdefault("grades", {})
    return data


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


# ---------------------------------------------------------
# 3) دوال مساعدة
# ---------------------------------------------------------
def flash(kind, text):
    # نخزن الرسالة ونعمل rerun علشان الصفحة تتحدث بالبيانات الجديدة
    st.session_state["flash"] = (kind, text)
    st.rerun()


def show_flash():
    if "flash" in st.session_state:
        kind, text = st.session_state.pop("flash")
        if kind == "success":
            st.success(text)
        else:
            st.error(text)


def calc_average(grades):
    # grades عبارة عن Dictionary: {"Math": 90, "Physics": 80}
    if len(grades) == 0:
        return 0
    total = 0
    for g in grades.values():
        total = total + g
    return round(total / len(grades), 2)


def valid_email(email):
    return "@" in email and "." in email and " " not in email


def strong_password_errors(password, student_id=""):
    # بترجع List بالشروط الناقصة في كلمة السر، لو فاضية يبقى الباسورد قوي
    errors = []
    if len(password) < 8:
        errors.append("Password must be at least 8 characters.")
    if not any(c.isupper() for c in password):
        errors.append("Password must contain an uppercase letter.")
    if not any(c.islower() for c in password):
        errors.append("Password must contain a lowercase letter.")
    if not any(c.isdigit() for c in password):
        errors.append("Password must contain a digit.")
    if not any(not c.isalnum() and c != " " for c in password):
        errors.append("Password must contain a special character (like @ # $ !).")
    lowered = password.lower()
    plain = lowered.translate(LEET_MAP)
    for word in WEAK_WORDS:
        if word in lowered or word in plain:
            errors.append("Password is too easy to guess (contains '" + word + "').")
    if student_id != "" and student_id in password:
        errors.append("Password must not contain the Student ID.")
    return errors


def validate_student(name, student_id, password, phone, email, data, current_id="", check_password=True):
    # بترجع List فيها كل الأخطاء، لو فاضية يبقى كله تمام
    errors = []

    # الاسم لازم يبقى ثلاثي على الأقل (اسم + اسم الأب + اسم الجد)
    if len(name.split()) < 3:
        errors.append("Name must have at least three names (first, father, grandfather).")

    if not student_id.isdigit():
        errors.append("Student ID must contain digits only.")
    elif current_id == "" and student_id in data["students"]:
        errors.append("This Student ID already exists.")

    if check_password:
        errors.extend(strong_password_errors(password, student_id))

    if not (phone.isdigit() and len(phone) == 11 and phone[:2] == "01"):
        errors.append("Phone must be 11 digits and start with 01.")

    if not valid_email(email):
        errors.append("Email is not valid.")
    else:
        # Set: بنجمع إيميلات باقي الطلاب علشان نمنع التكرار
        used_emails = set()
        for sid, info in data["students"].items():
            if sid != current_id:
                used_emails.add(info["email"].lower())
        if email.lower() in used_emails:
            errors.append("This email is already used by another student.")

    return errors


def search_students(students, text):
    # البحث بالـ ID أو الاسم أو الإيميل أو التخصص
    text = text.strip().lower()
    if text == "":
        return students
    found = {}
    for sid, info in students.items():
        if (text in sid
                or text in info["name"].lower()
                or text in info["email"].lower()
                or text in info["major"].lower()):
            found[sid] = info
    return found


def grades_text(grades):
    # بنحوّل الدرجات لنص واحد جنب كل مادة درجتها: "Math: 90 | Physics: 80"
    if len(grades) == 0:
        return "No grades"
    parts = []
    for course, grade in grades.items():
        parts.append(course + ": " + str(grade))
    return " | ".join(parts)


def students_rows(students, show_password):
    # بنحول الـ Dictionary لـ List من الصفوف علشان تتعرض في جدول
    rows = []
    for sid, info in students.items():
        row = {
            "ID": sid,
            "Name": info["name"],
            "Level": info["level"],
            "Major": info["major"],
            "Phone": info["phone"],
            "Email": info["email"],
        }
        if show_password:
            row["Password"] = info["password"]
        row["Grades"] = grades_text(info["grades"])
        rows.append(row)
    return rows


def student_label(sid, students):
    return sid + " - " + students[sid]["name"]


# ---------------------------------------------------------
# 4) صفحة تسجيل الدخول
# ---------------------------------------------------------
def login_page(data):
    st.title("🎓 Student Information Management System")
    st.caption("CET111 - Introduction to Computer Programming")

    role = st.selectbox("Login as", ROLES)

    if role == "Student":
        user_label = "Student ID"
    elif role == "Doctor":
        user_label = "Doctor email"
    else:
        user_label = "Username"

    with st.form("login_form"):
        user = st.text_input(user_label)
        pwd = st.text_input("Password", type="password")
        login_clicked = st.form_submit_button("Login")

    if login_clicked:
        user = user.strip()
        valid = False
        display_name = ""

        if role == "Registrar":
            if user == REGISTRAR_USER and pwd == REGISTRAR_PASS:
                valid = True
                display_name = "Registrar"
        elif role == "Student":
            if user in data["students"] and data["students"][user]["password"] == pwd:
                valid = True
                display_name = data["students"][user]["name"]
        else:
            user = user.lower()
            if user in data["doctors"] and data["doctors"][user]["password"] == pwd:
                valid = True
                display_name = data["doctors"][user]["name"]

        if valid:
            st.session_state["role"] = role
            st.session_state["user"] = user
            st.session_state["name"] = display_name
            st.rerun()
        else:
            st.error("Wrong login information. Please try again.")


# ---------------------------------------------------------
# 5) صفحات شؤون الطلاب (Registrar)
# ---------------------------------------------------------
def registrar_view_students(data):
    st.subheader("All Students / Search")
    text = st.text_input("Search by ID, name, email or major")
    found = search_students(data["students"], text)
    if len(found) == 0:
        st.info("No students found.")
    else:
        st.write("Number of students:", len(found))
        st.dataframe(students_rows(found, True))


def registrar_add_student(data):
    st.subheader("Add New Student")
    with st.form("add_student_form", clear_on_submit=True):
        name = st.text_input("Full name")
        student_id = st.text_input("Student ID (digits only)")
        password = st.text_input("Password", help=PASSWORD_HINT)
        phone = st.text_input("Phone (11 digits, starts with 01)")
        email = st.text_input("Email")
        level = st.selectbox("Level", LEVELS)
        major = st.selectbox("Major", MAJORS)
        add_clicked = st.form_submit_button("Add student")

    if add_clicked:
        name = name.strip()
        student_id = student_id.strip()
        phone = phone.strip()
        email = email.strip()
        errors = validate_student(name, student_id, password, phone, email, data)
        if len(errors) > 0:
            for e in errors:
                st.error(e)
        else:
            data["students"][student_id] = {
                "name": name,
                "password": password,
                "phone": phone,
                "email": email,
                "level": level,
                "major": major,
                "grades": {},
            }
            save_data(data)
            flash("success", "Student " + name + " was added successfully.")


def registrar_edit_student(data):
    st.subheader("Edit Student")
    students = data["students"]
    if len(students) == 0:
        st.info("There are no students to edit.")
        return

    sid = st.selectbox(
        "Select student",
        list(students.keys()),
        format_func=lambda x: student_label(x, students),
    )
    info = students[sid]

    # مكان الليفيل والتخصص الحاليين في القوائم (علشان يظهروا مختارين)
    level_index = LEVELS.index(info["level"]) if info["level"] in LEVELS else 0
    major_index = MAJORS.index(info["major"]) if info["major"] in MAJORS else 0

    with st.form("edit_form_" + sid):
        name = st.text_input("Full name", value=info["name"], key="e_name_" + sid)
        st.text_input("Student ID (cannot be changed)", value=sid, disabled=True, key="e_id_" + sid)
        password = st.text_input("Password", value=info["password"], key="e_pass_" + sid)
        phone = st.text_input("Phone", value=info["phone"], key="e_phone_" + sid)
        email = st.text_input("Email", value=info["email"], key="e_email_" + sid)
        level = st.selectbox("Level", LEVELS, index=level_index, key="e_level_" + sid)
        major = st.selectbox("Major", MAJORS, index=major_index, key="e_major_" + sid)
        save_clicked = st.form_submit_button("Save changes")

    if save_clicked:
        name = name.strip()
        phone = phone.strip()
        email = email.strip()
        # نتحقق من قوة الباسورد بس لو الريجسترار غيّره
        errors = validate_student(
            name, sid, password, phone, email, data,
            current_id=sid, check_password=(password != info["password"]),
        )
        if len(errors) > 0:
            for e in errors:
                st.error(e)
        else:
            info["name"] = name
            info["password"] = password
            info["phone"] = phone
            info["email"] = email
            info["level"] = level
            info["major"] = major
            save_data(data)
            flash("success", "Student data was updated.")


def registrar_delete_student(data):
    st.subheader("Delete Student")
    students = data["students"]
    if len(students) == 0:
        st.info("There are no students to delete.")
        return

    sid = st.selectbox(
        "Select student to delete",
        list(students.keys()),
        format_func=lambda x: student_label(x, students),
    )
    sure = st.checkbox("I am sure I want to delete this student")
    if st.button("Delete student"):
        if sure:
            deleted_name = students[sid]["name"]
            del students[sid]
            save_data(data)
            flash("success", "Student " + deleted_name + " was deleted.")
        else:
            st.warning("Please tick the confirmation box first.")


def registrar_doctors(data):
    st.subheader("Doctors Accounts")
    st.caption("Only the registrar can create doctor accounts, so nobody can register himself as a doctor.")

    with st.form("add_doctor_form", clear_on_submit=True):
        name = st.text_input("Doctor name")
        email = st.text_input("Doctor email")
        password = st.text_input("Password", help=PASSWORD_HINT)
        add_clicked = st.form_submit_button("Add doctor")

    if add_clicked:
        name = name.strip()
        email = email.strip().lower()
        errors = []
        if name == "":
            errors.append("Doctor name cannot be empty.")
        if not valid_email(email):
            errors.append("Email is not valid.")
        elif email in data["doctors"]:
            errors.append("This doctor email already exists.")
        errors.extend(strong_password_errors(password))

        if len(errors) > 0:
            for e in errors:
                st.error(e)
        else:
            data["doctors"][email] = {"name": name, "password": password}
            save_data(data)
            flash("success", "Doctor " + name + " was added.")

    st.divider()
    st.write("Registered doctors:")
    if len(data["doctors"]) == 0:
        st.info("No doctors yet.")
        return

    rows = []
    for email, info in data["doctors"].items():
        rows.append({"Name": info["name"], "Email": email, "Password": info["password"]})
    st.dataframe(rows)

    to_delete = st.selectbox("Select doctor to delete", list(data["doctors"].keys()))
    if st.button("Delete doctor"):
        del data["doctors"][to_delete]
        save_data(data)
        flash("success", "Doctor was deleted.")


def registrar_page(data):
    st.title("Registrar Dashboard")
    menu = st.sidebar.radio(
        "Menu",
        ["View / Search students", "Add student", "Edit student", "Delete student", "Doctors"],
    )
    show_flash()

    if menu == "View / Search students":
        registrar_view_students(data)
    elif menu == "Add student":
        registrar_add_student(data)
    elif menu == "Edit student":
        registrar_edit_student(data)
    elif menu == "Delete student":
        registrar_delete_student(data)
    else:
        registrar_doctors(data)


# ---------------------------------------------------------
# 6) صفحة الدكتور (Doctor)
#    الدكتور يقدر يتعامل مع الدرجات بس: يضيف - يعدل - يحذف
#    (مش بيعدل ولا بيحذف بيانات الطلاب نفسهم)
# ---------------------------------------------------------
def doctor_view_students(data):
    students = data["students"]
    st.subheader("Students")
    text = st.text_input("Search by ID, name, email or major")
    found = search_students(students, text)
    if len(found) == 0:
        st.info("No students found.")
    else:
        st.dataframe(students_rows(found, False))


def pick_student(students, key):
    # الدكتور يكتب اسم الطالب أو الـ ID، وبعدين يختار من نتايج البحث
    text = st.text_input("Search student by name or ID", key="find_" + key)
    if text.strip() == "":
        st.info("Type the student's name or ID to start.")
        return None
    found = search_students(students, text)
    if len(found) == 0:
        st.warning("No student matches your search.")
        return None
    return st.selectbox(
        "Select student",
        list(found.keys()),
        format_func=lambda x: student_label(x, students),
        key="pick_" + key,
    )


def doctor_add_grade(data):
    students = data["students"]
    st.subheader("Add / Update a Grade")
    sid = pick_student(students, "add")
    if sid is None:
        return
    with st.form("grade_form", clear_on_submit=True):
        st.write("Student:", student_label(sid, students))
        course = st.text_input("Course name")
        grade = st.number_input("Grade (0 - 100)", min_value=0, max_value=100, value=0)
        grade_clicked = st.form_submit_button("Save grade")

    if grade_clicked:
        course = course.strip()
        if course == "":
            st.error("Course name cannot be empty.")
        else:
            students[sid]["grades"][course] = grade
            save_data(data)
            flash("success", "Grade saved for " + students[sid]["name"] + " in " + course + ".")


def doctor_edit_delete_grade(data):
    students = data["students"]
    st.subheader("Edit / Delete a Grade")

    # البحث بيكون بس وسط الطلاب اللي عندهم درجات
    with_grades = {}
    for sid, info in students.items():
        if len(info["grades"]) > 0:
            with_grades[sid] = info

    if len(with_grades) == 0:
        st.info("No grades have been added yet.")
        return

    sid = pick_student(with_grades, "edit")
    if sid is None:
        return
    grades = students[sid]["grades"]
    course = st.selectbox("Course", list(grades.keys()), key="eg_course_" + sid)

    st.write("Current grade:", grades[course])
    new_grade = st.number_input(
        "New grade (0 - 100)",
        min_value=0,
        max_value=100,
        value=int(grades[course]),
        key="eg_value_" + sid + "_" + course,
    )

    if st.button("Save new grade"):
        grades[course] = new_grade
        save_data(data)
        flash("success", "Grade updated: " + course + " = " + str(new_grade) + ".")

    st.divider()
    sure = st.checkbox("I am sure I want to delete this grade", key="eg_sure_" + sid + "_" + course)
    if st.button("Delete grade"):
        if sure:
            del grades[course]
            save_data(data)
            flash("success", "Grade of " + course + " was deleted.")
        else:
            st.warning("Please tick the confirmation box first.")


def doctor_page(data):
    st.title("Doctor Dashboard")
    st.write("Welcome, Dr.", st.session_state["name"])
    show_flash()

    if len(data["students"]) == 0:
        st.info("There are no students registered yet.")
        return

    tab1, tab2, tab3 = st.tabs(["Students", "Add grade", "Edit / Delete grade"])
    with tab1:
        doctor_view_students(data)
    with tab2:
        doctor_add_grade(data)
    with tab3:
        doctor_edit_delete_grade(data)


# ---------------------------------------------------------
# 7) صفحة الطالب (Student)
# ---------------------------------------------------------
def student_page(data):
    sid = st.session_state["user"]
    info = data["students"].get(sid)

    # لو شؤون الطلاب مسحت الطالب وهو داخل
    if info is None:
        st.error("This account no longer exists.")
        return

    st.title("Student Dashboard")
    show_flash()

    st.subheader("My Information")
    st.write("**Name:**", info["name"])
    st.write("**Student ID:**", sid)
    st.write("**Level:**", info["level"])
    st.write("**Major:**", info["major"])
    st.write("**Phone:**", info["phone"])
    st.write("**Email:**", info["email"])

    st.divider()
    st.subheader("My Grades")
    if len(info["grades"]) == 0:
        st.info("No grades have been added yet.")
    else:
        rows = []
        for course, grade in info["grades"].items():
            rows.append({"Course": course, "Grade": grade})
        st.table(rows)
        st.metric("Average", calc_average(info["grades"]))

    st.divider()
    st.subheader("Change My Password")
    with st.form("change_pass_form", clear_on_submit=True):
        old_pass = st.text_input("Current password", type="password")
        new_pass = st.text_input("New password", type="password", help=PASSWORD_HINT)
        change_clicked = st.form_submit_button("Change password")

    if change_clicked:
        pass_errors = strong_password_errors(new_pass, sid)
        if old_pass != info["password"]:
            st.error("Current password is wrong.")
        elif len(pass_errors) > 0:
            for e in pass_errors:
                st.error(e)
        else:
            info["password"] = new_pass
            save_data(data)
            flash("success", "Password changed successfully.")


# ---------------------------------------------------------
# 8) البرنامج الرئيسي (Main)
# ---------------------------------------------------------
data = load_data()

if "role" not in st.session_state:
    login_page(data)
else:
    st.sidebar.write("Logged in as:", st.session_state["name"])
    st.sidebar.write("Role:", st.session_state["role"])
    if st.sidebar.button("Logout"):
        st.session_state.clear()
        st.rerun()

    role = st.session_state["role"]
    if role == "Registrar":
        registrar_page(data)
    elif role == "Doctor":
        doctor_page(data)
    else:
        student_page(data)