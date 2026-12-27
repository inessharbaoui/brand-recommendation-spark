p = r"C:\electronics_project\code\dashboard_v3.py"
lines = open(p, encoding="utf-8-sig").read().split("\n")

# locate the inserted header and the start of tab 4
i_with = next(i for i, l in enumerate(lines) if l.strip() == "with t3:")
i_tab4 = next(i for i, l in enumerate(lines) if l.strip() == "# ---------- tab 4 ----------")

# the block between them is the Evidence content: make sure each line is indented by 4 spaces
fixed = []
for l in lines[i_with + 1:i_tab4]:
    if l.strip() == "":
        fixed.append(l)
    elif l.startswith("    st.") or l.startswith("    ev") or l.startswith("    fig4"):
        fixed.append(l)          # already has 4 spaces: keep
    else:
        fixed.append("    " + l)

# put a blank line before tab 4 and rebuild
new = lines[:i_with + 1] + fixed + lines[i_tab4:]
open(p, "w", encoding="utf-8").write("\n".join(new))
print("fixed lines between", i_with + 1, "and", i_tab4)
