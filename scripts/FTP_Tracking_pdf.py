import pandas as pd
import PyPDF2 
import re




data = open("F:\FTP Tracking Data Developers Guide v4.1.pdf", 'rb')

pdfReader = PyPDF2.PdfFileReader(data)
print(pdfReader.numPages) 

pageObj = pdfReader.getPage(5) 
  
# extracting text from page 
print(pageObj.extractText()) 
data = pageObj.extractText()

#creating dictionary
data = {"data" : data}

#data taking in dataframe
df = pd.DataFrame(data,index=[0]) 
df

#removing unwanted lines
df = (df.iloc[0,0]).replace('\n', '').replace('[', '' ).replace(']', '').replace('Page | 6  Example Scan File  File name -','').replace("'","")

#removing single white space
df = re.sub(' (?! )', '', df)

#making list using split
df = df.split()

#delete list data using indexing 
del df[0:4]

reserve_data = df.pop(4)
del df[4:]
df

name = ['data type', 'data version', 'cstmr ref', 'alt ref','percel number']
res = {} 
for key in name: 
    for value in df: 
        res[key] = value 
        df.remove(value) 
        break
res


# reserve_data

#updating res dictionary with more key and values
res['percel number'] = reserve_data[:4]
res['scan date'] = reserve_data[4:12]
res['scan time'] = reserve_data[12:18]
res['location code'] = reserve_data[18:22]

res