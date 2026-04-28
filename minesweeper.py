# Python Version 2.7.3
# File: minesweeper.py
import json
from tkinter import *
from tkinter import messagebox as tkMessageBox
from collections import deque
import random
import platform
import time
from datetime import time, date, datetime

SIZE_X = 10
SIZE_Y = 10

STATE_DEFAULT = 0
STATE_CLICKED = 1
STATE_FLAGGED = 2

BTN_CLICK = "<Button-1>"
BTN_FLAG = "<Button-2>" if platform.system() == 'Darwin' else "<Button-3>"

window = None

class Minesweeper:

    def __init__(self, tk):

        # define theme configurations
        self.themes = {
            "classic": {
                "colors": {
                    1: "blue",
                    2: "green",
                    3: "red",
                    4: "purple",
                    5: "cyan",
                    6: "yellow",
                    7: "black",
                    8: "gray"
                },
                "bg": "SystemButtonFace",
                "fg": "black"
            },
            "dark": {
                "colors": {
                    1: "#4FC3F7",
                    2: "#81C784",
                    3: "#E57373",
                    4: "#BA68C8",
                    5: "#4DD0E1",
                    6: "#FFF176",
                    7: "#E0E0E0",
                    8: "#9E9E9E"
                },
                "bg": "#212121",
                "fg": "white"
            },
            "cartoon": {
                "colors": {
                    1: "#FF6B6B",
                    2: "#4ECDC4",
                    3: "#45B7D1",
                    4: "#96CEB4",
                    5: "#FFEAA7",
                    6: "#DDA0DD",
                    7: "#98D8C8",
                    8: "#F7DC6F"
                },
                "bg": "#FFF8E1",
                "fg": "#333333"
            }
        }
        
        self.current_theme = "classic"
        self.number_colors = self.themes[self.current_theme]["colors"]
        
        # import images
        self.images = {
            "plain": PhotoImage(file = "images/tile_plain.gif"),
            "clicked": PhotoImage(file = "images/tile_clicked.gif"),
            "mine": PhotoImage(file = "images/tile_mine.gif"),
            "flag": PhotoImage(file = "images/tile_flag.gif"),
            "wrong": PhotoImage(file = "images/tile_wrong.gif")
        }

        # set up frame
        self.tk = tk
        self.frame = Frame(self.tk)
        self.frame.pack()

        # set up labels/UI
        self.labels = {
            "time": Label(self.frame, text = "00:00:00"),
            "mines": Label(self.frame, text = "Mines: 0"),
            "flags": Label(self.frame, text = "Flags: 0"),
            "remaining": Label(self.frame, text = "Remaining: 0")
        }
        self.labels["time"].grid(row = 0, column = 0, columnspan = SIZE_Y) # top full width
        self.labels["mines"].grid(row = SIZE_X+1, column = 0, columnspan = int(SIZE_Y/3)) # bottom left
        self.labels["flags"].grid(row = SIZE_X+1, column = int(SIZE_Y/3), columnspan = int(SIZE_Y/3)) # bottom middle
        self.labels["remaining"].grid(row = SIZE_X+1, column = int(SIZE_Y*2/3), columnspan = int(SIZE_Y/3)) # bottom right

        # add restart button
        self.restart_button = Button(self.frame, text="Restart", command=self.restart)
        self.restart_button.grid(row = SIZE_X+2, column = 0, columnspan = int(SIZE_Y/2))
        
        # add theme selector
        self.theme_var = StringVar(self.frame)
        self.theme_var.set("classic") # default value
        self.theme_menu = OptionMenu(self.frame, self.theme_var, "classic", "dark", "cartoon", command=self.changeTheme)
        self.theme_menu.grid(row = SIZE_X+2, column = int(SIZE_Y/2), columnspan = int(SIZE_Y/2))

        self.end_time = ""
        self.restart() # start game
        self.updateTimer() # init timer

    # This is from where we are going to get the created field  !IMP
    def setup(self):
        # create flag and clicked tile variables
        self.flagCount = 0
        self.correctFlagCount = 0
        self.clickedCount = 0
        self.startTime = None

        # create buttons
        self.tiles = dict({})
        self.mines = 0
        for x in range(0, SIZE_X):
            for y in range(0, SIZE_Y):
                if y == 0:
                    self.tiles[x] = {}

                id = str(x) + "_" + str(y)
                isMine = False

                # tile image changeable for debug reasons:
                gfx = self.images["plain"]

                # currently random amount of mines
                if random.uniform(0.0, 1.0) < 0.1:
                    isMine = True
                    self.mines += 1

                tile = {
                    "id": id,
                    "isMine": isMine,
                    "state": STATE_DEFAULT,
                    "coords": {
                        "x": x,
                        "y": y
                    },
                    "button": Button(self.frame, image = gfx, width=16, height=16, bd=3, relief=RAISED, 
                                     bg="#D3D3D3", activebackground="#C0C0C0"),
                    "mines": 0 # calculated after grid is built
                }

                tile["button"].bind(BTN_CLICK, self.onClickWrapper(x, y))
                tile["button"].bind(BTN_FLAG, self.onRightClickWrapper(x, y))
                tile["button"].bind("<Enter>", self.onMouseEnterWrapper(x, y))
                tile["button"].bind("<Leave>", self.onMouseLeaveWrapper(x, y))
                tile["button"].grid( row = x+1, column = y ) # offset by 1 row for timer

                self.tiles[x][y] = tile

        # loop again to find nearby mines and display number on tile
        for x in range(0, SIZE_X):
            for y in range(0, SIZE_Y):
                mc = 0
                for n in self.getNeighbors(x, y):
                    mc += 1 if n["isMine"] else 0
                self.tiles[x][y]["mines"] = mc

    def restart(self):
        self.setup()
        self.refreshLabels()

    def refreshLabels(self):
        self.labels["flags"].config(text = "Flags: "+str(self.flagCount))
        self.labels["mines"].config(text = "Mines: "+str(self.mines))
        # Calculate remaining mines, ensure it's not negative
        remaining = max(0, self.mines - self.flagCount)
        self.labels["remaining"].config(text = "Remaining: "+str(remaining))
    
    def changeTheme(self, theme_name):
        # update current theme
        self.current_theme = theme_name
        self.number_colors = self.themes[theme_name]["colors"]
        
        # update UI elements with new theme colors
        theme_config = self.themes[theme_name]
        self.frame.config(bg=theme_config["bg"])
        
        # update labels
        for label in self.labels.values():
            label.config(bg=theme_config["bg"], fg=theme_config["fg"])
        
        # restart game to apply theme changes
        self.restart()

    def gameOver(self, won):
        for x in range(0, SIZE_X):
            for y in range(0, SIZE_Y):
                if self.tiles[x][y]["isMine"] == False and self.tiles[x][y]["state"] == STATE_FLAGGED:
                    self.tiles[x][y]["button"].config(image = self.images["wrong"])
                if self.tiles[x][y]["isMine"] == True and self.tiles[x][y]["state"] != STATE_FLAGGED:
                    self.tiles[x][y]["button"].config(image = self.images["mine"])

        self.tk.update()
        print(self.end_time)

        # create custom game over dialog with animation
        self.showGameOverDialog(won)
    
    def showGameOverDialog(self, won):
        # create a toplevel window for the dialog
        dialog = Toplevel(self.tk)
        dialog.title("Game Over")
        dialog.geometry("300x200")
        dialog.resizable(False, False)
        dialog.transient(self.tk)
        dialog.grab_set()
        
        # center the dialog
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (300 // 2)
        y = (dialog.winfo_screenheight() // 2) - (200 // 2)
        dialog.geometry(f"300x200+{x}+{y}")
        
        # set background based on win/lose
        bg_color = "#90EE90" if won else "#FFB6C1"
        dialog.config(bg=bg_color)
        
        # create message label for animation
        message = "You Win!" if won else "You Lose!"
        msg_label = Label(dialog, text="", font=("Arial", 24, "bold"), bg=bg_color, 
                          fg="green" if won else "red")
        msg_label.pack(pady=30)
        
        # create time label
        time_label = Label(dialog, text=f"Time: {self.end_time}", font=("Arial", 12), bg=bg_color)
        time_label.pack(pady=5)
        
        # create buttons frame
        buttons_frame = Frame(dialog, bg=bg_color)
        buttons_frame.pack(pady=20)
        
        # store animation control flag
        self._animation_running = True
        
        # create restart button
        restart_btn = Button(buttons_frame, text="Play Again", 
                            command=lambda: self.handleDialogResponse(dialog, True),
                            font=("Arial", 12), padx=10, pady=5)
        restart_btn.pack(side=LEFT, padx=10)
        
        # create quit button
        quit_btn = Button(buttons_frame, text="Quit", 
                         command=lambda: self.handleDialogResponse(dialog, False),
                         font=("Arial", 12), padx=10, pady=5)
        quit_btn.pack(side=LEFT, padx=10)
        
        # bind dialog close event to stop animation
        dialog.protocol("WM_DELETE_WINDOW", lambda: self.handleDialogResponse(dialog, False))
        
        # start text animation
        self.animateText(msg_label, message, 0, won)
    
    def animateText(self, label, message, index, won):
        if not self._animation_running:
            return
            
        if index < len(message):
            label.config(text=message[:index+1])
            label.after(150, lambda: self.animateText(label, message, index+1, won))
        else:
            # add blinking effect after text is fully displayed
            self.blinkText(label, won)
    
    def blinkText(self, label, won):
        if not self._animation_running:
            return
            
        current_fg = label.cget("fg")
        current_bg = label.cget("bg")
        
        # toggle between visible and invisible
        if current_fg != current_bg:
            label.config(fg=current_bg)
        else:
            # restore original color
            original_fg = "green" if won else "red"
            label.config(fg=original_fg)
        
        # schedule next blink
        label.after(500, lambda: self.blinkText(label, won))
    
    def handleDialogResponse(self, dialog, restart):
        # stop animation before destroying dialog
        self._animation_running = False
        dialog.destroy()
        if restart:
            self.restart()
        else:
            self.tk.quit()

    def updateTimer(self):
        ts = "00:00:00"
        if self.startTime != None:
            delta = datetime.now() - self.startTime
            ts = str(delta).split('.')[0] # drop ms
            if delta.total_seconds() < 36000:
                ts = "0" + ts # zero-pad
        self.labels["time"].config(text = ts)
        self.frame.after(500, self.updateTimer) # increased from 100ms to 500ms for better performance
        self.end_time = ts

    def getNeighbors(self, x, y):
        neighbors = []
        coords = [
            {"x": x-1,  "y": y-1},  #top right
            {"x": x-1,  "y": y},    #top middle
            {"x": x-1,  "y": y+1},  #top left
            {"x": x,    "y": y-1},  #left
            {"x": x,    "y": y+1},  #right
            {"x": x+1,  "y": y-1},  #bottom right
            {"x": x+1,  "y": y},    #bottom middle
            {"x": x+1,  "y": y+1},  #bottom left
        ]
        for n in coords:
            try:
                neighbors.append(self.tiles[n["x"]][n["y"]])
            except KeyError:
                pass
        return neighbors

    def onClickWrapper(self, x, y):
        return lambda Button: self.onClick(self.tiles[x][y])

    def onRightClickWrapper(self, x, y):
        return lambda Button: self.onRightClick(self.tiles[x][y])
    
    def onMouseEnterWrapper(self, x, y):
        return lambda Button: self.onMouseEnter(self.tiles[x][y])
    
    def onMouseLeaveWrapper(self, x, y):
        return lambda Button: self.onMouseLeave(self.tiles[x][y])

    def onClick(self, tile):
        if self.startTime == None:
            self.startTime = datetime.now()

        if tile["isMine"] == True:
            # end game
            self.gameOver(False)
            return

        # change image and visual style for clicked tile
        if tile["mines"] == 0:
            tile["button"].config(image = self.images["clicked"], relief=FLAT, bd=1, bg="#E8E8E8")
            self.clearSurroundingTiles(tile["id"])
        else:
            # use text with color instead of image for numbers
            color = self.number_colors.get(tile["mines"], "black")
            tile["button"].config(image = self.images["clicked"], text = str(tile["mines"]), 
                                 fg = color, compound = "center", font = ("Arial", 12, "bold"),
                                 relief=FLAT, bd=1, bg="#E8E8E8")
        # if not already set as clicked, change state and count
        if tile["state"] != STATE_CLICKED:
            tile["state"] = STATE_CLICKED
            self.clickedCount += 1
        # check win condition
        self.checkWinCondition()

    def onRightClick(self, tile):
        if self.startTime == None:
            self.startTime = datetime.now()

        # if not clicked
        if tile["state"] == STATE_DEFAULT:
            tile["button"].config(image = self.images["flag"])
            tile["state"] = STATE_FLAGGED
            tile["button"].unbind(BTN_CLICK)
            # if a mine
            if tile["isMine"] == True:
                self.correctFlagCount += 1
            self.flagCount += 1
            self.refreshLabels()
        # if flagged, unflag
        elif tile["state"] == 2:
            tile["button"].config(image = self.images["plain"])
            tile["state"] = 0
            tile["button"].bind(BTN_CLICK, self.onClickWrapper(tile["coords"]["x"], tile["coords"]["y"]))
            # if a mine
            if tile["isMine"] == True:
                self.correctFlagCount -= 1
            self.flagCount -= 1
            self.refreshLabels()

    def clearSurroundingTiles(self, id):
        queue = deque([id])

        while len(queue) != 0:
            key = queue.popleft()
            parts = key.split("_")
            x = int(parts[0])
            y = int(parts[1])

            for tile in self.getNeighbors(x, y):
                self.clearTile(tile, queue)

    def clearTile(self, tile, queue):
        if tile["state"] != STATE_DEFAULT:
            return

        if tile["mines"] == 0:
            tile["button"].config(image = self.images["clicked"], relief=FLAT, bd=1, bg="#E8E8E8")
            queue.append(tile["id"])
        else:
            # use text with color instead of image for numbers
            color = self.number_colors.get(tile["mines"], "black")
            tile["button"].config(image = self.images["clicked"], text = str(tile["mines"]), 
                                 fg = color, compound = "center", font = ("Arial", 12, "bold"),
                                 relief=FLAT, bd=1, bg="#E8E8E8")

        tile["state"] = STATE_CLICKED
        self.clickedCount += 1
        # check win condition after each tile is cleared
        self.checkWinCondition()
    
    def checkWinCondition(self):
        # Win condition: all non-mine tiles are clicked
        if self.clickedCount == (SIZE_X * SIZE_Y) - self.mines:
            self.gameOver(True)
    
    def onMouseEnter(self, tile):
        # highlight tile on mouse enter if not clicked
        if tile["state"] == STATE_DEFAULT:
            # create a subtle highlighted effect by changing relief
            # keep bd constant to avoid layout shifts
            tile["button"].config(relief=SUNKEN)
    
    def onMouseLeave(self, tile):
        # restore tile appearance on mouse leave
        if tile["state"] == STATE_DEFAULT:
            tile["button"].config(relief=RAISED)

## END OF CLASSES ###

def main():
    # create Tk instance
    window = Tk()
    # set program title
    window.title("Minesweeper")
    # make window non-resizable to prevent layout shifts
    window.resizable(False, False)
    # create game instance
    minesweeper = Minesweeper(window)
    # run event loop
    window.mainloop()

if __name__ == "__main__":
    main()
