#Card Description | On play text | Amount
# 5:10% | 4:15% | 3:25% | 1:50%
failure=[
    ["FDesc1","fText1",10],
    ["FDesc2","fText2",10],
    ["FDesc3","fText3",10],
    ["FDesc4","fText4",10],
    ["FDesc5","fText5",10],
    ["FDesc6","fText6",15],
    ["FDesc7","fText7",15],
    ["FDesc8","fText8",15],
    ["FDesc9","fText9",15],
    ["FDesc10","fText10",25],
    ["FDesc11","fText11",25],
    ["FDesc12","fText12",25],
    ["FDesc13","fText13",50]
    ]

def Failure(i):
    #Cards to sabotage other players from stealing
    return failure[i]
