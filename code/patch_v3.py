p = r"C:\electronics_project\code\dashboard_v3.py"
s = open(p, encoding="utf-8-sig").read()
key = '    st.subheader("How reliable is each aspect for " + pt + "?")'
assert key in s
s = s.replace(key, "# ---------- tab 3 ----------\nwith t3:\n" + key, 1)
s = s.replace("use_container_width=True", "width='stretch'")
open(p, "w", encoding="utf-8").write(s)
print("patched")
