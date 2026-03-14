# League Gimmick database discord bot.

#todo:  remove gimmick? update gimmick description, Last played display / entry (updates on win lose button! Also displays if it was a win?) Maybe a remove button...?
#claimgimmick - assign your username to a gimmick


# Add an ".env" file with TOKEN=your_token_here, or just plaintext it lol
import os #Uses "pip install python-dotenv" to read the .env file for the bot token.

import discord
from discord import ui, Interaction
from discord.ext import commands
import dataset #apparently a nice and simple wrapper
from datetime import datetime, timezone
import pytz #timezone garbage
from random import randint
import re

#Async nonsense
import functools
import typing
import asyncio

#Load environment variables (bot token)
load_dotenv() #Comment out if you wanna use plaintext
TOKEN = os.getenv("TOKEN")

#Load gimmick database - local for now but could be anywhere
db = dataset.connect('sqlite:///gimmicks.db')

#Async nonsense
def to_thread(func: typing.Callable) -> typing.Coroutine:
    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        return await asyncio.to_thread(func, *args, **kwargs)
    return wrapper

#Change this to "retrieveGimmick" with an optional argument for title. Roll random if null  
@to_thread
def retrieveGimmick(gimmickTitle=None):
    if gimmickTitle == None:
        result = db.query('SELECT * FROM Gimmick ORDER BY RANDOM() LIMIT 1')#Pick a random entry from the DB!
        for Gimmick in result:
            gimmickTable = Gimmick
    else:
        #gimmickTable = db['Gimmick'].find_one(title=gimmickTitle) #try to find the title
        statement = "SELECT * FROM Gimmick WHERE LOWER(Title) = '" + gimmickTitle.casefold() + "' LIMIT 1"
        result = db.query(statement)
        for Gimmick in result:
            gimmickTable = Gimmick
    if gimmickTable == None:
        print("Attempting to read null from DB - likely due to the entry requested not being found. Probably should alert user") 
        return
    gimmickTable['Frequency'] += 1 #increment
    db['Gimmick'].update(gimmickTable, ['Title'])
    return gimmickTable

@to_thread
def updateWinLoss(Title, bWin, bDecrement):
    table = db['Gimmick']
    row = table.find_one(title=Title)
    if bWin:
        if bDecrement:
            row['Wins'] -= 1
        else:
            row['Wins'] += 1
    else:
        if bDecrement:
            row['Losses'] -= 1
        else:
            row['Losses'] += 1
    db['Gimmick'].update(row, ['Title'])
    
def formatDateString(dateString):
    PST = pytz.timezone("US/Arizona")
    date_format = '%Y-%m-%d %H:%M:%S.%f%z'
    try:
        dateObj = datetime.strptime(dateString, date_format)
    except:
        date_format = '%Y-%m-%d %H:%M:%S' #manually entered dates (legacy)
        try:
            dateObj = datetime.strptime(dateString, date_format)
        except:
            return dateString #unformatted string because very broke
    dateObj = dateObj.astimezone(PST)
    formattedDateString = dateObj.strftime("%m/%d/%Y, %I:%M:%S %p")
    return formattedDateString
  
# This function is input title, look up DB then return formatted embed. Basically, update the database then run this to get an updated display.
def constructGimmickDisplay(gimmickTitle):
    table = db['Gimmick']
    g = table.find_one(title=gimmickTitle) #g is the actual dictionary
    embed=discord.Embed(
    title=g['Title'],
        #description="Your next gimmick is...",
        color=discord.Color.blue())
    
    #embed.set_thumbnail(url="") # Have not implemented, not really needed
    embed.add_field(name="**Description**", value=g['Description'], inline=False)
    embed.add_field(name="Created by __" + str(g['Author']) + "__ on:", value=formatDateString(g['Date']), inline=False)
    embed.add_field(name="Rolls", value=g['Frequency'], inline=True)
    embed.add_field(name="Wins", value=g['Wins'], inline=True)
    embed.add_field(name="Losses", value=g['Losses'], inline=True)
    #Last rolled by? Last rolled date?
    embed.set_footer(text="Try $newgimmick \"Gimmick Name\" \"Gimmick Description\"!")
    if g['Image'] is not None:
        embed.set_image(url=g['Image'])
    return embed

# Converting datetime to string. was causing problems in sql and I don't care lol. Sending along the message date as a datetime then converting to string. 
def WriteNewGimmick(title, desc, author, messageDate, imageURL):
    table = db['Gimmick']
    table.insert(dict(Date=str(messageDate), Title=title, Description=desc, Author=author, Frequency=0, Wins=0, Losses=0, Image=imageURL)) #Make the entry

intents = discord.Intents.default()
#intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix='$', intents=intents)

#Making a view class here to make the timeout a full 24 hours (keeps the buttons alive!) Could roll the buttons into this
class MainView(discord.ui.View):
    def __init__(self):
        print("init")
        super().__init__(timeout=86400)

class WinButton(ui.Button):
    def __init__(self, thisTitle, *, label='Win', **kwargs): 
        super().__init__(label=label, **kwargs)
        self.thisTitle = thisTitle
        self.buttonPressed = False
        print(self.thisTitle)
    async def callback(self, interaction: Interaction):
        if not self.buttonPressed:
            await updateWinLoss(self.thisTitle, True, False)
            self.buttonPressed = True
            self.style = discord.ButtonStyle.green #Works now! you have to update the message!
            #em_followup = discord.Embed(title="Congrats on your win", color=0x00FF00) # this ended up looking messy
            em = constructGimmickDisplay(self.thisTitle) #construct an embed with updated values
            await interaction.response.edit_message(embed=em, view=self.view) 
        else:
            await updateWinLoss(self.thisTitle, True, True)
            self.buttonPressed = False
            self.style = discord.ButtonStyle.gray
            em = constructGimmickDisplay(self.thisTitle) #construct an embed with updated values
            await interaction.response.edit_message(embed=em, view=self.view)

#Kinda bad repeated function but whatever
class LoseButton(ui.Button):
    def __init__(self, thisTitle, *, label='Lose', **kwargs): #this might not be how you throw a variable in
        super().__init__(label=label, **kwargs)
        self.thisTitle = thisTitle
        self.buttonPressed = False
        print(self.thisTitle)
    async def callback(self, interaction: Interaction):
        if not self.buttonPressed:
            await updateWinLoss(self.thisTitle, False, False)
            self.buttonPressed = True
            self.style = discord.ButtonStyle.red #Works now! you have to update the message!
            em = constructGimmickDisplay(self.thisTitle) #construct an embed with updated values
            await interaction.response.edit_message(embed=em, view=self.view) #how do I get view here... pass along a ref?
        else:
            await updateWinLoss(self.thisTitle, False, True)
            self.buttonPressed = False
            self.style = discord.ButtonStyle.gray
            em = constructGimmickDisplay(self.thisTitle) #construct an embed with updated values
            await interaction.response.edit_message(embed=em, view=self.view)

#display a list of all available commands - built in help command


#add an argument for a specific gimmick
@bot.command(name="gimmick", description="Displays a gimmick.")
#@bot.tree.describe(title = 'Gimmick title to roll - defaults to random')
async def gimmick(ctx, title:str=None):
    """Display a gimmick. gimmick "gimmick name" displays a specific gimmick

    Parameters
    -----------
    title: title:str=None
        the title of the gimmick to roll - defaults to random
    """
    view = MainView()
    g = await retrieveGimmick(title)
    winButton = WinButton(g['Title']) #stores the title into the button for updating... theoretically
    loseButton = LoseButton(g['Title']) 
    view.add_item(winButton)
    view.add_item(loseButton)
    embed = constructGimmickDisplay(g['Title']) #construct an embed with the rolled gimmick
    await ctx.send(embed=embed, view=view)

#Claim a gimmick, setting the user to you own.
@bot.command(name="claimgimmick", description="Claim a gimmick.")   
async def claimgimmick(ctx, title:str=None):
    """Not implemented"""
    print('need to implement')

# Add an entry (gimmick) to the db. Doing this with arguments ATM, not really sure if there is a better way.

@bot.command(name="newgimmick", description="Enter a new gimmick. ") 
async def newgimmick(ctx, title: str, desc: str):
    """Enter a new gimmick. $newgimmick \"Gimmick Name\" \"Gimmick Description\""""
    print(ctx.message.created_at)
    imageURL = None
    #Looks at attachments, get URL, send that along to be saved in the DB
    for attachment in ctx.message.attachments:
        imageURL = attachment.url
    WriteNewGimmick(title, desc, ctx.author.display_name, ctx.message.created_at, imageURL) #swapped to display name (chosen name lol)
    await ctx.send('Gimmick set by ' + ctx.author.display_name) 

#Listen event for misspellings
@bot.listen()
async def on_message(message):
    if re.search(r'(?i)we need a gimmick', message.content):
        print("Heard message")
        ctx = await bot.get_context(message)
        await gimmick(ctx)

# This context menu command only works on messages - doesn't seem to work lol. not the best UI anyways
@bot.tree.context_menu(name='Roll random gimmick')
async def contextMenuRollRandomGimmick(interaction: discord.Interaction, message: discord.Message):
    ctx = await bot.get_context(message)
    await gimmick(ctx)

bot.run('TOKEN') #Uses .env token. Swap with plaintext if lazy AF