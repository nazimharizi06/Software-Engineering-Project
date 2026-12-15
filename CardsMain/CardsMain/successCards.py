#Card description | item name | base amount | bonus room name | bonus amount
# 4:5% | 3:10% | 2:16%    
success=[
    ["SDesc1","iName1",5,"bonus",2],
    ["SDesc2","iName2",5,"bonus",4],
    ["SDesc3","iName3",5,"bonus",6],
    ["SDesc4","iName4",5,"bonus",6],
    ["SDesc5","iName5",10,"bonus",4],
    ["SDesc6","iName6",10,"bonus",2],
    ["SDesc7","iName7",10,"bonus",4],
    ["SDesc8","iName8",16,"bonus",6],
    ["SDesc9","iName9",16,"bonus",6]
    ]


def Success(i):
    #Cards to increase success chance when stealing
    return success[i]
