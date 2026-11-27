# -*- coding: utf-8 -*-
"""Generate QBlade ASCII project files from v13 geometry (formats from source)."""
import math
import os

D = r"C:\qb_run"
os.makedirs(D, exist_ok=True)
CAMBER = 0.025
PITCH = 185.0
CAP = 19.0
CHORD = [(r, c * 1.02) for r, c in [
    (5.5, 9.0), (8, 11.0), (10, 12.5), (13, 14.0), (18, 15.0),
    (25, 17.0), (45, 19.0), (90, 17.0), (118, 14.0), (126, 10.0), (130, 6.0)]]
THICK = [(5.5, 3.0), (8, 3.6), (10, 4.0), (13, 4.4), (18, 4.5),
         (25, 4.3), (45, 3.8), (90, 3.0), (118, 2.2), (126, 1.5), (130, 0.8)]
STATIONS = [10, 14, 18, 23, 28, 34, 42, 52, 64, 76, 88, 101, 112, 119, 124, 127.5, 130]
TC = 0.196


def interp(pts, x):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    if x <= xs[0]: return ys[0]
    if x >= xs[-1]: return ys[-1]
    for i in range(len(xs)-1):
        if xs[i] <= x <= xs[i+1]:
            t = (x-xs[i])/(xs[i+1]-xs[i])
            return ys[i]*(1-t)+ys[i+1]*t
    return ys[-1]


# airfoil (.afl)
def naca_yt(x, tc):
    return 5*tc*(0.2969*math.sqrt(x)-0.1260*x-0.3516*x*x+0.2843*x**3-0.1015*x**4)
def naca_yc(x):
    p=0.4
    if x<p: return CAMBER/(p*p)*(2*p*x-x*x)
    return CAMBER/((1-p)**2)*((1-2*p)+2*p*x-x*x)
def naca_dyc(x):
    p=0.4
    if x<p: return 2*CAMBER/(p*p)*(p-x)
    return 2*CAMBER/((1-p)**2)*(p-x)
xs=[0.5*(1-math.cos(math.pi*i/100)) for i in range(101)]
up,lo=[],[]
for x in xs:
    yt=naca_yt(x,TC); yc=naca_yc(x); th=math.atan(naca_dyc(x))
    up.append((x-yt*math.sin(th), yc+yt*math.cos(th)))
    lo.append((x+yt*math.sin(th), yc-yt*math.cos(th)))
with open(os.path.join(D,"v13_foil.afl"),"w",encoding="utf-8") as f:
    f.write("v13_foil\n")
    for x,y in up[::-1]+lo[1:]: f.write("%10.5f %10.5f\n"%(x,y))

# polar (.plr)
a0=-math.radians(103*CAMBER); stall=math.radians(14)
def polar(a):
    ae=math.radians(a)-a0
    if abs(ae)<=stall:
        cl=2*math.pi*ae; cd=0.018+0.012*cl*cl+0.12*CAMBER
    else:
        cl=2*math.pi*stall*math.sin(2*ae)*0.9
        cd=0.035+0.9*(abs(ae)-stall)+0.12*CAMBER
        cl=math.copysign(abs(cl),ae)
    return cl,cd,-0.02*cl
with open(os.path.join(D,"v13_polar_360.plr"),"w",encoding="utf-8") as f:
    f.write("----------------------------------------QBlade Multi RE Polar File--------------------------------------------------\n")
    f.write("Generated with : v13 generator\nArchive Format: 310002\n\n")
    f.write("----------------------------------------Object Names----------------------------------------------------------------\n")
    f.write("%-40s %-20s - the polar name\n"%("v13_polar_360","POLARNAME"))
    f.write("%-40s %-20s - the airfoil name\n"%("v13_foil","FOILNAME"))
    f.write("\n----------------------------------------Parameters------------------------------------------------------------------\n")
    f.write("%-40s %-20s\n"%(round(TC*100,1),"THICKNESS"))
    f.write("%-40s %-20s\n"%(0,"ISDECOMPOSED"))
    f.write("%-20s%-20s- Reynolds\n"%("REYNOLDS","6.0000E+04"))
    f.write("\n----------------------------------------Polar Data------------------------------------------------------------------\n")
    f.write("%-20s%-20s%-20s%-20s\n"%("AOA","CL","CD","CM"))
    for a in range(-180,181):
        cl,cd,cm=polar(a)
        if abs(a)>40:
            ar=math.radians(abs(a)-40)
            cl_s=2*math.pi*math.sin(2*math.radians(40))*math.sin(2*ar)*0.6
            cd_s=0.05+1.1*(1-math.cos(ar))
            cl=math.copysign(abs(cl_s),a); cd=max(cd,cd_s)
        f.write("%-20.6f%-20.6f%-20.6f%-20.6f\n"%(a,cl,cd,cm))

# blade (.bld)
with open(os.path.join(D,"v13_blade.bld"),"w",encoding="utf-8") as f:
    f.write("----------------------------------------QBlade Blade Definition File------------------------------------------------\n")
    f.write("Generated with : v13 generator\nArchive Format: 310002\n\n")
    f.write("----------------------------------------Object Name-----------------------------------------------------------------\n")
    f.write("v13_blade OBJECTNAME\n\n")
    f.write("----------------------------------------Parameters------------------------------------------------------------------\n")
    f.write("HAWT ROTORTYPE\n2 NUMBLADES\n\n")
    f.write("----------------------------------------Blade Data------------------------------------------------------------------\n")
    f.write("POS [m] CHORD [m] TWIST [deg] OFFSET_X [m] OFFSET_Y [m] TAXIS [-] POLAR_FILE\n")
    for r in STATIONS:
        beta=min(math.degrees(math.atan(PITCH/(2*math.pi*r))),CAP)
        f.write("%.4f %.5f %.3f 0.00000 0.00000 0.5000 v13_polar_360.plr\n"%(r/1000.,interp(CHORD,r)/1000.,beta))

# turbine (.trb)
with open(os.path.join(D,"v13_turbine.trb"),"w",encoding="utf-8") as f:
    f.write("----------------------------------------QBlade Turbine Definition File----------------------------------------------\n")
    f.write("Generated with : v13 generator\nArchive Format: 310002\n\n")
    f.write("----------------------------------------Object Name-----------------------------------------------------------------\n")
    f.write("v13_turbine OBJECTNAME\n\n")
    f.write("----------------------------------------Rotor Definition------------------------------------------------------------\n")
    for k,v in [("BLADEFILE","v13_blade.bld"),("TURBTYPE",0),("NUMBLADES",2),("ROTORCONFIG",0),
                ("ROTATIONALDIR",0),("DISCTYPE",0),("NUMPANELS",20)]:
        f.write("%-40s %-20s\n"%(v,k))
    f.write("\n----------------------------------------Turbine Geometry Parameters-------------------------------------------------\n")
    for k,v in [("OVERHANG",0.0),("SHAFTTILT",0.0),("ROTORCONE",0.0),("CLEARANCE",0.0),("XTILT",0.0),
                ("YTILT",0.0),("TOWERHEIGHT",0.0),("TOWERTOPRAD",0.0),("TOWERBOTRAD",0.0)]:
        f.write("%-40s %-20s\n"%(v,k))
    f.write("\n----------------------------------------Aerodynamic Models----------------------------------------------------------\n")
    for k,v in [("DYNSTALLTYPE",0),("TF_OYE",0.0),("AM_GB",0.0),("TF_ATE",0.0),("TP_ATE",0.0),
                ("2PLIFTDRAG",0),("HIMMELSKAMP",0),("TOWERSHADOW",0),("TOWERDRAG",0.0)]:
        f.write("%-40s %-20s\n"%(v,k))
    f.write("\n----------------------------------------Wake Type------------------------------------------------------------------\n")
    f.write("%-40s %-20s\n"%(1,"WAKETYPE"))  # unsteady BEM
    f.write("\n----------------------------------------Vortex Wake Parameters------------------------------------------------------\n")
    for k,v in [("WAKEINTTYPE",0),("WAKEROLLUP",0),("TRAILINGVORT",0),("SHEDVORT",0),
                ("CONVECTIONTYPE",0),("WAKERELAXATION",0.3),("FIRSTWAKEROW",1.0),("MAXWAKESIZE",20000),
                ("MAXWAKEDIST",20.0),("WAKEREDUCTION",0.00001),("WAKELENGTHTYPE",0),("CONVERSIONLENGTH",1.0),
                ("NEARWAKELENGTH",1.0),("ZONE1LENGTH",1.0),("ZONE2LENGTH",1.0),("ZONE3LENGTH",1.0),
                ("ZONE1FACTOR",1),("ZONE2FACTOR",1),("ZONE3FACTOR",1)]:
        f.write("%-40s %-20s\n"%(v,k))
    f.write("\n----------------------------------------Vortex Core Parameters------------------------------------------------------\n")
    for k,v in [("BOUNDCORERADIUS",0.2),("WAKECORERADIUS",0.2),("VORTEXVISCOSITY",0.0),
                ("VORTEXSTRAIN",0),("MAXSTRAIN",2.0)]:
        f.write("%-40s %-20s\n"%(v,k))
    f.write("\n----------------------------------------Gamma Iteration Parameters--------------------------------------------------\n")
    for k,v in [("GAMMARELAXATION",0.3),("GAMMAEPSILON",0.001),("GAMMAITERATIONS",20)]:
        f.write("%-40s %-20s\n"%(v,k))
    f.write("\n----------------------------------------Unsteady BEM Parameters------------------------------------------------------\n")
    for k,v in [("POLARDISC",20),("BEMTIPLOSS",1),("BEMSPEEDUP",1.0)]:
        f.write("%-40s %-20s\n"%(v,k))
    f.write("\n----------------------------------------Structural Model-------------------------------------------------------------\n")
    f.write("%-40s %-20s\n"%("","STRUCTURALFILE"))
    f.write("%-40s %-20s\n"%(0,"GEOMSTIFFNESS"))
    f.write("\n----------------------------------------Turbine Controller------------------------------------------------------------\n")
    f.write("%-40s %-20s\n"%(0,"CONTROLLERTYPE"))
    f.write("%-40s %-20s\n"%("","CONTROLLERFILE"))
    f.write("%-40s %-20s\n"%("","PARAMETERFILE"))

# simulation (.sim)
with open(os.path.join(D,"v13_sim.sim"),"w",encoding="utf-8") as f:
    f.write("----------------------------------------QBlade Simulation Definition File------------------------------------------\n")
    f.write("Generated with : v13 generator\nArchive Format: 310002\n\n")
    f.write("----------------------------------------Object Name-----------------------------------------------------------------\n")
    f.write("v13_sim OBJECTNAME\n\n")
    f.write("----------------------------------------Simulation Type-------------------------------------------------------------\n")
    f.write("0 ISOFFSHORE\n\n")
    f.write("----------------------------------------Turbine Parameters---------------------------------------------------------\n")
    f.write("TURB1\n")
    for k,v in [("TURBFILE","C:/qb_run/v13_turbine.trb"),("TURBNAME","v13_turbine"),("INITIAL_YAW",0),
                ("INITIAL_PITCH",0),("INITIAL_AZIMUTH",0),("STRSUBSTEP",1),("RELAXSTEPS",0),
                ("PRESCRIBETYPE",1),("RPMPRESCRIBED",3700),("TINTEGRATOR",0),("STRITERATIONS",1),
                ("MODNEWTONITER",0),("GLOBPOS_X",0),("GLOBPOS_Y",0),("GLOBPOS_Z",0),
                ("EVENTFILE",""),("LOADINGFILE",""),("SIMFILE",""),("MOTIONFILE","")]:
        f.write("    %-40s %-20s\n"%(v,k))
    f.write("END_TURB1\n\n")
    f.write("----------------------------------------Simulation Settings-------------------------------------------------------\n")
    for k,v in [("TIMESTEP",0.001),("NUMTIMESTEPS",2000),("RAMPUP",0.5),("ADDDAMP",0.0),
                ("ADDDAMPFACTOR",1.0),("WAKEINTERACTION",0.0)]:
        f.write("%-40s %-20s\n"%(v,k))
    f.write("\n----------------------------------------Wind Input-----------------------------------------------------------------\n")
    for k,v in [("WNDTYPE",0),("WNDNAME",""),("STITCHINGTYPE",0),("WINDAUTOSHIFT",0),("SHIFTTIME",0),
                ("MEANINF",0.0),("HORANGLE",0),("VERTANGLE",0),("PROFILETYPE",0),("SHEAREXP",0.2),
                ("ROUGHLENGTH",0.0002),("DIRSHEAR",0),("REFHEIGHT",0)]:
        f.write("%-40s %-20s\n"%(v,k))
    f.write("\n----------------------------------------Ocean Depth, Waves and Currents-------------------------------------------\n")
    for k,v in [("WATERDEPTH",0.0),("WAVEFILE",""),("WAVESTRETCHING",0),("SEABEDSTIFF",100000.0),
                ("SEABEDDAMP",0.2),("SEABEDSHEAR",0.3),("SURF_CURR_U",0.0),("SURF_CURR_DIR",0.0),
                ("SURF_CURR_DEPTH",30.0),("SUB_CURR_U",0.0),("SUB_CURR_DIR",0.0),("SUB_CURR_EXP",0.14),
                ("SHORE_CURR_U",0.0),("SHORE_CURR_DIR",0.0)]:
        f.write("%-40s %-20s\n"%(v,k))
    f.write("\n----------------------------------------Global Mooring System------------------------------------------------------\n")
    f.write("%-40s %-20s\n"%("","MOORINGSYSTEM"))
    f.write("\n----------------------------------------Environmental Parameters---------------------------------------------------\n")
    for k,v in [("DENSITYAIR",1.225),("VISCOSITYAIR",1.5e-5),("DENSITYWATER",1025.0),
                ("VISCOSITYWATER",1e-6),("GRAVITY",9.81)]:
        f.write("%-40s %-20s\n"%(v,k))
    f.write("\n----------------------------------------Output Parameters----------------------------------------------------------\n")
    for k,v in [("STOREREPLAY",0),("STOREFROM",0.0),("STOREAERO",1),("STOREBLADE",1),
                ("STORESTRUCT",0),("STOREHYDRO",0),("STORECONTROLLER",0)]:
        f.write("%-40s %-20s\n"%(v,k))
    f.write("\n----------------------------------------Modal Analysis Parameters--------------------------------------------------\n")
    for k,v in [("CALCMODAL",0),("MINFREQ",0.1),("DELTAFREQ",0.1)]:
        f.write("%-40s %-20s\n"%(v,k))

print("files in",D)
for f in sorted(os.listdir(D)): print(" ",f, os.path.getsize(os.path.join(D,f)))
