import tkinter as tk, sys, time
r = tk.Tk(); r.title("iRacing falso"); r.geometry("500x120+300+300"); r.attributes("-topmost", True); e = tk.Entry(r, width=60); e.pack(pady=30)
def intro(_): open("chat_falso.txt", "a", encoding="utf-8").write(e.get() + "\n"); e.delete(0, "end")
e.bind("<Return>", intro); r.after(500, lambda: (r.focus_force(), e.focus_force())); r.after(60000, r.destroy); r.mainloop()
