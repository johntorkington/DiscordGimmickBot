#"tool" used to populate / reset the gimmick data. No UI just enter in the function you wanna run and send it

import dataset #apparently a nice and simple wrapper
import datetime

db = dataset.connect('sqlite:///gimmicks.db')

#Used to slam in gimmicks manually. I used this to transfer everything from google sheets
def insertOriginalGimmicks():
    table = db['Gimmick']
    Unknown = "Unknown"
    table.insert(dict(Date=str(datetime.datetime(2022, 10, 24)), Title='Example Gimmick', Description='Example Description', Frequency=3, Wins=1, Losses=2, Author=Unknown))
  
def dropAllTable():
    table = db['Gimmick']
    table.drop()
    print("Table dropped")
    
#dropAllTable()
#insertOriginalGimmicks()