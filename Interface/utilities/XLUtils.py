import openpyxl


def getRowCount(file, sheetName):
    workbook = openpyxl.load_workbook(file)
    return workbook[sheetName].max_row


def getColumnCount(file, sheetName):
    workbook = openpyxl.load_workbook(file)
    return workbook[sheetName].max_column


def readData(file, sheetName, rownum, columnno):
    workbook = openpyxl.load_workbook(file)
    return workbook[sheetName].cell(row=rownum, column=columnno).value


def writeData(file, sheetName, rownum, columnno, data):
    workbook = openpyxl.load_workbook(file)
    workbook[sheetName].cell(row=rownum, column=columnno).value = data
    workbook.save(file)
