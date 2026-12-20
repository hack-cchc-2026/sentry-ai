import ezdxf
doc=ezdxf.new('R2010',units=4)
space=doc.modelspace()
# Synthetic corridor with a partition, three openings and two service runs (mm).
for path in [
    [(0,0),(0,5200),(10600,5200),(10600,0),(9500,0)],
    [(8500,0),(5100,0)],[(4100,0),(0,0)],
    [(0,1850),(2400,1850)],[(3300,1850),(7300,1850)],
    [(8200,1850),(10600,1850)],[(4700,1850),(4700,5200)],
    [(1200,3850),(1200,950),(9400,950),(9400,3900)],
    [(5800,950),(5800,3900),(7700,3900)]
]:
    for start,end in zip(path,path[1:]):
        space.add_line(start,end)
for x,y in [(1200,3850),(9400,3900),(7700,3900)]:
    for sign in [-1,1]:
        space.add_line((x-150,y+sign*150),(x+150,y-sign*150))
doc.saveas('pasillo.dxf')
