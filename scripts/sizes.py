"""How large a product really is beside another: roughly, in centimetres, by what its PHOTO shows (three lemons, a cabbage and its wedge).

Until 2027-01-01 a fruit or a vegetable had one of three sizes by its weight, so an orange, a head of garlic and most cabbages began equal, and an orange
that led its order was drawn larger than the cabbage behind it. The first line whose words are in the name decides, so the particular stands before the
general. It need not be exact: a quarter more or less is not seen, twice is."""
import math
KILO_PACK=14.5                                                            # a kilo of rice: the side of the square its face would fill. Size 1
CM=[(l.split('|')[0].strip().split(','),float(l.split('|')[1])) for l in """
אבטיח חתוך,מלון חתוך,מארז פירות,חתוך בקופסה,חתוכה,קלופה,קלוף קופסה,חתוך בכוס | 16
ארוז עם השורש,על מצע | 22
טעם הטבע,חסלט,סנפרוסט,דורות,סלט,לקט,ערכת,מרק | 23
מגש | 42
אבטיח | 38
שק תפוזים | 34
תפוח אדמה,תפוחי אדמה | 19
דק דק,גמדי,נשנושי,קצוץ,פטרי | 15
כרובית סגולה,כרובית כתומה,פרחי כרובית | 19
כרוב סיני | 30
כרוב אדום | 27
כרובית | 26
כרוב | 30
שורש סלרי | 27
סלרי,כרישה,למון גראס | 38
קנה סוכר | 22
קייל,מנגולד,תרד,רוקט | 32
פאק | 27
חסה עגולה | 22
חסה,אנדיב | 28
אננס | 31
פומלית,אשכולית | 21
פומלה | 28
מלון,פפאיה | 25
דלעת,דלורית,קוביות דלעת | 27
בננות | 27
ענבים | 22
חציל בלאדי | 30
חצילונים | 17
חציל | 27
דייקון,צנון לבן | 28
צנון,צנונית,לפת | 19
קולורבי,שומר | 26
ברוקולי,ברוקומיני,ארטישוק ירושלמי | 23
ארטישוק | 18
פטרוזיליה,כוסברה,שמיר,נענע,מנטה,בזיליקום,בזיל,סלק (מנגולד) | 25
בצל ירוק,עירית,אספרגוס,רוזמרין,מרווה,אורגנו,טימין,זעתר,טרגון,לואיזה,שיבה,קורנית,רוקולה,גרגר,חמציץ,עלי | 23
תירס | 24
גזר | 23
בטטה,בטטות | 22
זוקיני,קישוא | 20
מלפפון | 19
מנגו,קוקוס,רימון,פיטאיה,אנונה,חבוש | 19
פלפל חריף,צ'ילי | 14
פלפל | 18
אבוקדו,סלק,אגס,נאשי | 17
תפוח,אפרסק,נקטרינה,אפרסמון,בצל,סברס,גויאבה,קרמבולה | 16
עגבניות שרי,עגבניות מגי,עגבניות לחות | 13
עגבני,תפוז,שזיף,חומוס,שעועית,אפונ,נבט,פולי,אדממה | 15
קלמנטינ,לימון,קיווי,פסיפלורה,פיג'ואה,תאנ,ג'ינג'ר,כורכום,שאלוט,שום,תמר,ערמונים | 13
תות,פטל,אוכמני,דובדבן,פרח | 11
""".strip().splitlines()]
def cm(name): return next((v for ws,v in CM if any(w in name for w in ws)),None)
def size(name,weight,fresh,ratio,fill):
    """beside a kilo pack, which is 1"""
    try: w=float(weight or 0)
    except ValueError: w=0
    if not fresh: return min(1.15,max(.46,(w or .3)**(1/3)))
    side=cm(name) or 18
    return min(2.4,max(.5,side*math.sqrt(min(ratio,1/ratio)*max(.35,fill))/KILO_PACK))
