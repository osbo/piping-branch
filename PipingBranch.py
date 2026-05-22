import numpy as np #I use numpy arrays
import matplotlib.pyplot as plt #I use matplotlib to visualize the pipe system
from mpl_toolkits.mplot3d import Axes3D #this is another add-on to give 3d support
import math #I use math.pi

#add references
#pipe: https://catalog.wosupply.com/product/720200
#tee: https://catalog.wosupply.com/product/645121
#elbow: https://catalog.wosupply.com/product/602111
#k-factors: https://neutrium.net/fluid-flow/pressure-loss-from-fittings-excess-head-k-method/

#constants
Cp = 4.1955 #specific heat of water at a constant pressure, kJ/(kg K)
dT = 5 #change in water temperature (degrees celsius/kelvin)
rho = 999.7 #density at 10 degrees celsius, kg/m^3 #change to rho
kinematicviscosity = 1.307 * 10**(-6) #m^2/s
relativeroughness = 0.001 #no units, but roughness/diameter

#conversion factors
kgpersecondtompg = 264.172 * 60
inchestometers = 0.0254
feettometers = inchestometers * 12
meterstoinches = 39.3701
lbfttokgm = 1.488
lbstokg = 0.453592

#input variables
optimizationfactor = 50 #on a scale from 0-100, where 0 is only optimizing for weight and 10 is only optimizing for pressure
detail = 0.01 #a parameter that can be adjusted for performance, represents the step size as a percent of the distance between the headers
furthestmove = 5 #a parameter that can be adjusted for performance, represents the furthest the pipes can move in lengths between the headers
headersstart = 40
headersend = 52
advancedoptimization = False #this activates another optimization layer that optimizes each point in every possible order

#graphing controls
showheaderpipes = True
showbranchpipes = True
showservicepipes = True
showcomponents = True
showfittings = False
showtext = False
showfirstbranchpipes = False
vibrancy = 1
linewidthmultiplier=25


class component: #this is a class for all of the components
    def __init__(self, name, reference, x, y, z, heat):
        self.name = name #I don't do anything with the names yet
        self.reference = reference #or the reference
        self.x = x
        self.y = y
        self.z = z
        self.location = [x,y,z] #I'm storing the location both as individual coordinates and as a list of 3
        self.heat = heat
        self.lit = False #this is for debugging the tree structure
        self.type = "component" #this is used in some logic
    
    def getweight(self, weight): #the code isnt' concerned with the weight of the components, because that will not change, so it just marks the component to be plotted
        self.lit = True
    
    def makejoints(self): #this is the end of a recursion algorithm, does nothing because it is the end of the line
        pass
    
    def setparent(self, parent): #there is some redudancy in this function, it makes sure that there is both a parent and a child in the relationship
        self.parent = parent
        self.parent.setchild(self)

    def getpressure(self,pressure): #starts a recursion algorithm, most of it is in the pipe class
        length = 0 #starts a new total length at 0 to be added to
        self.parent.getpressure(length,self,pressure)

class pipe: #class for all pipes, header, branch, and service
    def __init__(self, start, end, type, heat):
        self.children = [] #children is a list
        self.startx = start[0]
        self.starty = start[1]
        self.startz = start[2]
        self.start = start #same coordinate system as with the components
        self.endx = end[0]
        self.endy = end[1]
        self.endz = end[2]
        self.end = end #store the start and the end of the pipe rather than a vector or another way to describe a line
        self.type = type #this time we need to declare the type of the pipe in its initialization, because there are three types of pipe
        self.lit = False #two debugging booleans
        self.lit2 = False
        self.length = distance(self.start,self.end) #length of the pipe

        self.Q = float(heat) #kilowatts, heat information provided by another part of my code
        self.mdot = self.Q/Cp/dT #kg/s
        #mdot = Q (kilowatts) / Cp (kJ/(kg K)) / dT (Degrees Celsius or Kelvin)
        #mdot = kilowatts / Cp (kilowatt * second / kg K) / dT (Degrees Celsius or Kelvin)
        #mdot = kg / second
        #mdot = m/s * m*2 * kg/m^3, kg/s

        #mdot (kg/s) -> flow rate (gallons per minute, gpm)
        #mdot (kg/s) / rho (kg/m^3) = m^3/s
        #m^3/s * 264.172 / 60 = gpm
        #mdot / rho * 264 / 60 = flow rate (gpm)
        
        self.flowrate = self.mdot / rho
        #add a variable for each unit
        self.flowrategpm = self.flowrate * kgpersecondtompg #translate to gpm
        self.diameterinches = 0.259 * self.flowrategpm**0.449 #meters, through a curve fit of the navy specification
        self.diameter = self.diameterinches * inchestometers
        self.vfps = 3.06 * self.flowrategpm**0.196 #meters per second, through another curve fit of the navy specification
        self.v = self.vfps * feettometers

        #my old algorithm to do this:

        # if self.Q == 200:
        #     print("heat load (kilowatts): " + str(self.Q))
        #     print("mdot (kg/s): " + str(self.mdot))
        #     print("flow rate (m^3/s): " + str(self.mdot / rho))
        #     print("flow rate (gps): " + str(self.mdot / rho * 264.172))
        #     print("flow rate (gpm): " + str(self.mdot / rho * 264.172 * 60))
        #     print("diameter (inches): " + str(0.259 * (self.mdot / rho * 264.172 * 60)**0.449))
        #     print("")

        # if self.Q == 25:
        #     toprint = True
        # else:
        #     toprint = False
        
        # if toprint:
        #     print(self.Q)
        #     print(self.mdot)

        # if self.mdot >= math.pi*(6/2*0.3048/12)**2*12*0.3048*rho:
        #     self.v = 12*0.3048 #ft/s converted to m/s
        #     self.r = math.sqrt(self.mdot/self.v/rho/math.pi)
        #     # if toprint:
        #     #     print("1")
        #     self.path = 1
        # elif self.mdot >= math.pi*(6/2*0.3048/12)**2*9*0.3048*rho:
        #     self.r = 6/2*0.3048/12 #diameter in inches converted to radius in meters
        #     self.v = self.mdot/math.pi/(self.r**2)/rho
        #     # if toprint:
        #     #     print("2")
        #     self.path = 2
        # elif self.mdot >= math.pi*(3/2*0.3048/12)**2*9*0.3048*rho:
        #     self.v = 9*0.3048
        #     self.r = math.sqrt(self.mdot/self.v/rho/math.pi)
        #     # if toprint:
        #     #     print("3")
        #     self.path = 3
        # elif self.mdot >= math.pi*(3/2*0.3048/12)**2*6*0.3048*rho:
        #     self.r = 3/2*0.3048/12
        #     self.v = self.mdot/math.pi/(self.r**2)/rho
        #     # if toprint:
        #     #     print("4")
        #     self.path = 4
        # else:
        #     self.v = 6*0.3048
        #     self.r = math.sqrt(self.mdot/self.v/rho/math.pi)
        # #     if toprint:
        # #         print("5")
        #     self.path = 5
        # self.diameter = self.r*2
        
        # if toprint:
        #     print(self.r)
        #     print("\n")

        #now finding the weight of the pipe:
        self.odinches = 1.042*self.diameterinches+0.29 #through a curve fit from a 70/30 CuNi pipe datasheet and unit conversions
        self.wallthicknessinches = 0.015*self.diameterinches+0.05 #same with this
        self.idinches = self.odinches-self.wallthicknessinches*2 #inner diameter wasn't listed, but can be found
        self.id = self.idinches * 0.0254 #unit conversion
        #weight is the weight of the dry pipe, through a curve fit, + the weight of the water in the pipe, multiplied by the length of the pipe
        #turn 13.35 into a constant

        self.weight = (self.idinches*self.wallthicknessinches*13.35*lbfttokgm + (self.id/2)**2*math.pi*rho) * self.length #13.35 is from a curve fit of diameter vs. weight
        if self.type == "header": #we aren't including the weight of the header pipes
            self.weight = 0

        #debugging:
        # print("diameter: " + str(self.diameter*39.3701))
        # print("outer diameter: " + str(self.odinches))
        # print("inner diameter: " + str(self.idinches))
        # print("wall thickness: " + str(self.wallthicknessinches))
    
    # def setwidth(self, width):
    #     self.width = width
    
    def setparent(self, parent): #like the component version
        self.parent = parent
        self.parent.setchild(self)
    
    def setchild(self, child): #make sure there are no duplicates
        if child not in self.children:
            self.children.append(child)
    
    def getweight(self, weight): #my weight and pressure alogorithms modify an external array, adding their weight one by one
        #this is helpful for debugging and also there are some issues with variables being mutable/immutable
        self.lit = True
        weight.append(self.weight)
        for i in self.children: #recursion
            i.getweight(weight)
    
    def makejoints(self): #another recursive function that adds tees and bends between each pipe
        newchildren = [] #I need to replace the old set of children with a new set of children, the connections, so make a new list
        for i in self.children:
            if i.type == "component": #easy case, if it's the end of the line
                newchildren.append(i)
                i.setparent(self)
            elif self.type == i.type: #if it's the same type of pipe, eg. branch -> branch or service -> service
                newchildren.append(bend(i.start,self,i)) #make a bend (elbow) and add it to the 
                i.setparent(newchildren[-1]) #set the pipe that's in question's parent to the new bend
            else: #if it's not the same type of pipe
                newchildren.append(tee(i.start,self,i)) #make an elbow and add it to the new children
                i.setparent(newchildren[-1]) #set the pipe that's in question's parent to the new bend
            i.makejoints() #continue the recursion down the chain
        self.children = newchildren #reset the children list
    
    def getpressure(self,length,component,pressure): #pressure recursive algorithm for service pipes
        if self.type != "branch": #until we reach a branch pipe, add up the length of pipe
            length += self.length
            self.parent.getpressure(length,component,pressure) #recursion
        else: #once we reach a branch pipe
            lastpipe = component.parent #get the pipe that has the right inner diameter and mass flow rate
            specificvelocity = lastpipe.mdot / (math.pi * (lastpipe.id/2)**2 * rho) #calculate the actual speed of the water based on the mass flow rate of the water in the pipe
            Re = specificvelocity * lastpipe.id / kinematicviscosity #Reynold's number for the pipe
            #darcy friction factor (Moody equation) = 0.0055 * (1 + (2 x 10^4 * relative roughness + 10^6/Reynold's number)^(1/3))
            darcyfrictionfactor = 0.0055*(1+(2*10**4*relativeroughness+10**6/Re)**(1/3)) #using Moody's equation
            #delta pressure = length * 1/2 * darcy friction factor * density * velocity^2 / diameter
            pressure.append(length * 1/2 * rho * specificvelocity**2 / lastpipe.id * darcyfrictionfactor) #Pascals, using Darcy-Weisbach Equation
            
            #debugging:
            # print("service pipe:")
            # print("mass flow rate: " + str(self.mdot))
            # print("velocity: " + str(specificvelocity))
            # print("inner diameter: " + str(lastpipe.id))
            # print("kinematic viscosity: " + str(kinematicviscosity))
            # print("Re: " + str(Re))
            # print("relative roughness: " + str(relativeroughness))
            # print("darcy friction factor: " + str(darcyfrictionfactor))
            # print("length: " + str(length))
            # print("density: " + str(rho))
            # print("pressure: " + str(pressure[-1]))
            # print("")

    def branchpressure(self,pressure,massflowrate): #this is the more complex algorithm to find the pressure in the branch pipes
        # axis.text(self.start[0],self.start[1],self.start[2], "real length: " + str(round(self.length,2)), size="x-small")
        childrenorder = [] #first we need to order the children in order of what is closest to the start of the pipe
        childrentoorder = list(self.children) #make an unordered list and an ordered list
        elbow = None #remember which child was an elbow, not a tee
        for i in range(len(self.children)): #for each child
            closestchild = None
            for ii in childrentoorder:
                if ii.type == "bend": #remember which child was an elbow
                    elbow = ii
                if closestchild == None: #if it's the first child to be ordered
                    closestchild = ii
                elif distance(self.start,ii.start) <= distance(self.start,closestchild.start): #if it's closer than the other ones chosen
                    closestchild = ii #make it the closest one
            childrenorder.append(closestchild) #add the closest child remaining in the unordered list to the ordered list
            childrentoorder.remove(closestchild) #remove that one from the unordered list
        if elbow != None: #if there was an elbow (all but last branch pipe)
            childrenorder.remove(elbow) #make sure the elbow is at the end of the ordered list
            childrenorder.append(elbow)

        #debugging
        # for i in childrenorder:
        #     i.light2()

        lengthstart = self.start #this version of the pressure algorithm calculated the pressure on sections of the pipe between each fitting, so we need a start and end cursor
        totallength = 0 #for debugging
        # axis.text(self.startx,self.starty,self.startz, str(round(self.v,2)) + "\n", size="x-small")
        for i in childrenorder: #for each fitting/bend on the pipe
            if i.type == "tee": #if the child is a tee
                if i.children[0].type == "service": #it could either be a tee to a service pipe
                    self.lit2 = True
                    lengthend = i.start #the other part to the cursor counting the sub-length of the pipe, is set to the location of the fitting
                    length = distance(lengthstart,lengthend) #find the distance between the two parts of the cursor
                    length += 0.4*self.diameter #add the k-factor for through the tee
                    # I haven't yet added the width of the fittings yet, I can soon (it's an easy change)
                    #v = mdot / (pi * r**2 * rho)
                    specificvelocity = massflowrate / (math.pi * (self.id/2)**2 * rho) #find the velocity in this portion of the pipe
                    #the mass flow rate is different in the different parts of the pipe, so there will be different velocities
                    Re = specificvelocity * self.id / kinematicviscosity #Reynold's number calculation (I think this formula is correct, I'm using one for kinematic viscosity)
                    darcyfrictionfactor = 0.0055*(1+(2*10**4*relativeroughness+10**6/Re)**(1/3)) #determine the darcy fruction factor through the moody equation
                    pressure.append(length * 1/2 * rho * specificvelocity**2 / self.id * darcyfrictionfactor) #use the darcy-weisbach equation and multiply it by length to determine the pressure in this portion of the pipe
                    
                    #debugging:
                    # print("branch pipe:")
                    # print("original mass flow rate: " + str(self.mdot))
                    # print("current mass flow rate: " + str(massflowrate))
                    # print("original velocity: " + str(self.v))
                    # print("velocity: " + str(specificvelocity))
                    # print("inner diameter: " + str(self.id))
                    # print("kinematic viscosity: " + str(kinematicviscosity))
                    # print("Re: " + str(Re))
                    # print("relative roughness: " + str(relativeroughness))
                    # print("darcy friction factor: " + str(darcyfrictionfactor))
                    # print("length: " + str(length))
                    # print("density: " + str(rho))
                    # print("pressure: " + str(pressure[-1]))
                    # print("")
                    # axis.plot3D([lengthstart[0],lengthend[0]],[lengthstart[1],lengthend[1]],[lengthstart[2],lengthend[2]])
                    # axis.text(lengthstart[0],lengthstart[1],lengthstart[2], "\n" + str(round(specificvelocity,2)), size="x-small")
                    totallength += distance(lengthstart,lengthend)

                    lengthstart = lengthend #move the starting cursor to the ending cursor, so we can evaluate the next section of the pipe
                    massflowrate -= i.children[0].mdot #subtract the water going to the component through the tee from the branch pipe's mass flow rate
                else: #or it could be a tee to the header pipe
                    self.lit2 = True
                    lengthend = self.end #this is similar to the last one
                    length = distance(lengthstart,lengthend)
                    #except we don't add a k-factor
                    #v = mdot / (pi * r**2) / rho
                    specificvelocity = massflowrate / (math.pi * (self.id/2)**2) / rho
                    Re = specificvelocity * self.id / kinematicviscosity
                    if Re == 0: #this catches cases that couldn't exist in the real world to still pass them through the math
                        Re = 1
                    darcyfrictionfactor = 0.0055*(1+(2*10**4*relativeroughness+10**6/Re)**(1/3))
                    pressure.append(length * 1/2 * rho * specificvelocity**2 / self.id * darcyfrictionfactor)
                    # axis.plot3D([lengthstart[0],lengthend[0]],[lengthstart[1],lengthend[1]],[lengthstart[2],lengthend[2]])
                    # axis.text(lengthstart[0],lengthstart[1],lengthstart[2], "\n" + str(round(specificvelocity,2)), size="x-small")
                    totallength += distance(lengthstart,lengthend)
                    #and except we don't move the cursor
            elif i.type == "bend":
                self.lit2 = True
                lengthend = i.start #this is also similar
                length = distance(lengthstart,lengthend)
                length += 0.45*self.diameter #add the k-factor for through the elbow
                #v = mdot / (pi * r**2) / rho
                specificvelocity = massflowrate / (math.pi * (self.id/2)**2) / rho
                Re = specificvelocity * self.id / kinematicviscosity
                darcyfrictionfactor = 0.0055*(1+(2*10**4*relativeroughness+10**6/Re)**(1/3))
                pressure.append(length * 1/2 * rho * specificvelocity**2 / self.id * darcyfrictionfactor)
                # axis.plot3D([lengthstart[0],lengthend[0]],[lengthstart[1],lengthend[1]],[lengthstart[2],lengthend[2]])
                # axis.text(lengthstart[0],lengthstart[1],lengthstart[2], "\n" + str(round(specificvelocity,2)), size="x-small")
                i.children[0].branchpressure(pressure,massflowrate) #and we run this function again for the next pipe in the branch pipe
                totallength += distance(lengthstart,lengthend)
    
    def light2(self): #debugging
        self.lit2 = True

class tee: #class for tees
    def __init__(self, location, parent, child):
        tees.append(self) #add this object to the tees list
        self.start = location
        self.x = location[0]
        self.y = location[1]
        self.z = location[2]
        self.parent = parent
        self.children = [child] #the child is declared in the initialization
        self.type = "tee"
        self.lit = False
        self.lit2 = False
        self.diameter = self.parent.diameter #diameter is inherited to determine weight
        self.diameterinches = self.diameter * meterstoinches
        self.weightlbs = (0.6*(self.diameterinches)**2.2+0.196) #weight from a curve fit from a manufacturer's datasheet
        self.weight = self.weightlbs * lbstokg
        #debugging:
        # print("tee diameter: " + str(self.parent.diameter*39.3701) + ", weight: " + str(self.weight*2.20462))

    def setparent(self, parent):
        self.parent = parent
        self.parent.setchild(self)
    
    def setchild(self, child):
        if child not in self.children:
            self.children.append(child)

    def getweight(self, weight): #part of the recursion, but adds its own weight
        self.lit = True
        weight.append(self.weight)
        for i in self.children:
            i.getweight(weight)
    
    def getpressure(self,length,component,pressure): #much simpler than the code for the pipe, adds the k-factor for its own length to the recursion
        length += 1*self.diameter #k-factor
        self.parent.getpressure(length,component,pressure)
    
    def light2(self): #debugging
        self.lit2 = True

class bend: #similar to tee
    def __init__(self, location, parent, child):
        bends.append(self)
        self.start = location
        self.x = location[0]
        self.y = location[1]
        self.z = location[2]
        self.parent = parent
        self.children = [child]
        self.type = "bend"
        self.lit = False
        self.lit2 = False
        self.diameter = self.parent.diameter
        self.diameterinches = self.diameter * meterstoinches
        self.weightlbs = (0.08*(self.diameterinches)**2.89) #another curve fit
        self.weight = self.weightlbs * lbstokg
        # print("elbow diameter: " + str(self.parent.diameter*39.3701) + ", weight: " + str(self.weight*2.20462))

    def setparent(self, parent):
        self.parent = parent
        self.parent.setchild(self)
    
    def setchild(self, child):
        if child not in self.children:
            self.children.append(child)

    def getweight(self, weight):
        self.lit = True
        weight.append(self.weight)
        for i in self.children:
            i.getweight(weight)
    
    def getpressure(self,length,component,pressure): #uses the k-factor for a long-radius elbow, and adds it to the length and continues the recursion
        length += 0.45*self.diameter #k-factor
        self.parent.getpressure(length,component,pressure)
        
    def light2(self):
        self.lit2 = True

def findmidpoint(components): #a fuction that finds the midpoint of a cloud of points, takes the average of all 3 axis
    xvalues = np.array([row.x for row in components])
    yvalues = np.array([row.y for row in components])
    zvalues = np.array([row.z for row in components])
    return [np.average(xvalues),np.average(yvalues),np.average(zvalues)]

def vector(start,end): #a function that finds the vector between two points
    return [end[0]-start[0],end[1]-start[1],end[2]-start[2]]

def distance(start,end): #a function that finds the distance between two points
    return math.sqrt((end[0]-start[0])**2 + (end[1]-start[1])**2 + (end[2]-start[2])**2)

def dot(vector1,vector2): #returns the dot product of two 3d vectors
    return vector1[0]*vector2[0] + vector1[1]*vector2[1] + vector1[2]*vector2[2]

def findclosestpoint(point,start,end): #finds the closest point on a line segment to a point in 3d space
    vectortoend = vector(start,end) #from the start of the line to the end of the line
    vectortopoint = vector(start,point) #from the start of the line to the point
    t = dot(vectortopoint,vectortoend)/dot(vectortoend,vectortoend) #dot product / dot product
    closest = [] #closest coordinate as a 3 element array
    if t < 0: #out of the range, beyond the start of the line
        for i in range(3):
            closest.append(start[i])
    elif t > 1: #out of the range, beyond the end of the line
        for i in range(3):
            closest.append(end[i])
    else: #in the range, t is a percent down the line
        for i in range(3):
            closest.append(start[i]+t*(end[i]-start[i]))
    return closest

def createpipes(pipes,start,end,parent,child,type,heat): #this is a function to create pipes between two points in space
    pipestart = list(start) #another two-cursor system, of 3 element lists
    pipeend = list(start)
    numpipes = 0 #counter for the parent/child relationships later
    if start[0] != end[0]: #for each dimension that's not equal, there needs to a be a pipe bridging the difference
        #this isn't through a loop because I wanted it to go across then across then up then across
        pipeend[0] = end[0] #the cursor moves to the ending coordinate on one axis
        pipes.append(pipe(list(pipestart),list(pipeend),type,heat)) #make a pipe between the two cursors, connecting the points only in one dimension at a time
        pipestart = list(pipeend) #move the starting cursor to the new end of the pipe
        numpipes += 1 #increase the number of pipes
    if start[2] != end[2]: #same for the remaining two dimensions
        pipeend[2] = end[2]
        pipes.append(pipe(list(pipestart),list(pipeend),type,heat))
        pipestart = list(pipeend)
        numpipes += 1
    if start[1] != end[1]:
        pipeend[1] = end[1]
        pipes.append(pipe(list(pipestart),list(pipeend),type,heat))
        pipestart = list(pipeend)
        numpipes += 1
    if numpipes == 1: #these three options are for each possible number of pipes, creating the parent/child relationships between the pipes
        #these relationships couldn't have been created before because the children pipes didn't exist when their parents were being initialized
        pipes[-1].setparent(parent) #set the parent for the newest pipe
        if child != None: #sometimes this function can be called with a child target already, if not, set the child later
            pipes[-1].setchild(child)
    if numpipes == 2: #the 2 and 3 pipe systems are similar, they just create more parent/child relationships along the way
        pipes[-2].setparent(parent)
        pipes[-2].setchild(pipes[-1])
        pipes[-1].setparent(pipes[-2])
        if child != None:
            pipes[-1].setchild(child)
    if numpipes == 3:
        pipes[-3].setparent(parent)
        pipes[-3].setchild(pipes[-2])
        pipes[-2].setparent(pipes[-3])
        pipes[-2].setchild(pipes[-1])
        pipes[-1].setparent(pipes[-2])
        if child != None:
            pipes[-1].setchild(child)
    if child != None:
        child.setparent(pipes[-1])
    return

headera=0 #which header do we move from

if headera == 0: #sets the other header
    headerb = 1
if headera == 1:
    headerb = 0

optimizationfactor2 = 100-optimizationfactor #sets the other side of the optimization factor

headerpipes = [] #list for the header pipes
branchpipes = [] #list for the branch pipes
tees = [] #set up two lists for all of the tees and bends to go in
bends = []
servicepipes = [] #make a list for the service pipes

data = open('/Users/carlosborne/Documents/Projects/Piping Branch/2023 Carl Piping Branch/Previous Code/text.txt', "r") #read the text file
data = data.read().split("\n") #split the file into a list of each line

starboardheaderdata = data[0].split(",") #the headers are the first two lines, extract the information from those two lines
portheaderdata = data[1].split(",")
#make two headers (I decided start and ends on the x axis to make them lines not just points, no heat load)
#adjust 40 and 52
headerpipes.append(pipe([headersstart,float(starboardheaderdata[1]),float(starboardheaderdata[2])],[headersend,float(starboardheaderdata[1]),float(starboardheaderdata[2])],"header",0))
headerpipes.append(pipe([headersstart,float(portheaderdata[1]),float(portheaderdata[2])],[headersend,float(portheaderdata[1]),float(portheaderdata[2])],"header",0))

totalheat = 0 #all of the heat load will be added up
components = [] #list for the components
for i in range(len(data) - 2):
    componentinfo = data[i + 2].split(",") #extract the information about each component
    components.append(component(componentinfo[0],componentinfo[1],float(componentinfo[2]),float(componentinfo[3]),float(componentinfo[4]),float(componentinfo[5]))) #and create components with the information
    totalheat += components[-1].heat #add the heat information to the variable

midpoint = findmidpoint(components) #find the midpoint of all of the components

totaldeltax = 0 #variables for a really big vector
totaldeltay = 0
totaldeltaz = 0

for i in range(len(components)): #for each component
    tempdeltax = midpoint[0] - float(components[i].x) #find the variance in each direction
    tempdeltay = midpoint[1] - float(components[i].y)
    tempdeltaz = midpoint[2] - float(components[i].z)
    if tempdeltax < 0: #but the absolute value
        tempdeltax = tempdeltax * -1
    if tempdeltay < 0:
        tempdeltay = tempdeltay * -1
    if tempdeltaz < 0:
        tempdeltaz = tempdeltaz * -1
    totaldeltax = totaldeltax + tempdeltax #and add it to the totals
    totaldeltay = totaldeltay + tempdeltay
    totaldeltaz = totaldeltaz + tempdeltaz

planenormal = [totaldeltax,totaldeltay,totaldeltaz] #this gives us a vector for the total variance in 3d from the midpoint, or a normal vector for a plane

figure = plt.figure() #for graphing
axis = figure.add_subplot(111, projection='3d') #3d plot

planex = np.linspace(37.5,52.5,20) #also for graphing, create a plane to graph in the 3d space
planey = np.linspace(-7.5,7.5,20)
planex, planey = np.meshgrid(planex,planey) #x and y are the axis, but z is the output of the plane function
planez = -1 * (planenormal[0] * (planex-midpoint[0]) + planenormal[1] * (planey-midpoint[1])) / planenormal[2] + midpoint[2]

groupa = [] #a list for the components on each side of the plane
groupb = []

for i in components: #determine if each component is on what side of the plane
    if planenormal[0]*(i.x-midpoint[0]) + planenormal[1] * (i.y-midpoint[1]) + planenormal[2] * (i.z-midpoint[2]) >= 0: #this is the plane function, higher or lower than 0 will tell us above or below the plane
        groupa.append(i) #based on the results, add to respective list
    else:
        groupb.append(i)

if headerpipes[0].startz - headerpipes[0].endz != 0: #determine the direction that the header pipes are parallel in
    parallel = 2 #header pipes are along the z axis
elif headerpipes[0].starty - headerpipes[0].endy != 0:
    parallel = 1 #header pipes are along the y axis
else:
    parallel = 0 #header pipes are along the x axis
direction1 = parallel #these directions will be the order in which the pipes move, so the branch pipes will be created in the same orientation even if the system is rotated any way
direction2 = (parallel+1)%3
direction3 = (parallel+2)%3

def runprogram(point1,point2,point3): #this is the part of the program that gets repeated with each run
    firstpoint = [0,0,0] #these three points are the three points along the way for the header pipes to reach
    secondpoint = [0,0,0]
    thirdpoint = [0,0,0]

    firstpoint[direction1] = point1[direction1] #make each point alone
    firstpoint[direction2] = point2[direction2] #each time we are moving the point in one dimension
    firstpoint[direction3] = point1[direction3]
    createpipes(branchpipes,point1,firstpoint,headerpipes[headera],None,"branch",totalheat) #create a pipe with the total heat of all of the components between the first header and the first point
    temp=branchpipes[-1] #remember this pipe to set its child later

    secondpoint[direction1] = point3[direction1] #this time we are moving up to the coordinate of the point on the other header
    secondpoint[direction2] = point2[direction2] #but we keep the other coordinates
    secondpoint[direction3] = point1[direction3]
    createpipes(branchpipes,firstpoint,secondpoint,temp,None,"branch",totalheat) #make a pipe between the first point and the second
    temp.setchild(branchpipes[-1]) #set the child
    temp=branchpipes[-1] #and remember this pipe too

    thirdpoint[direction1] = point3[direction1]
    thirdpoint[direction2] = point2[direction2]
    thirdpoint[direction3] = point3[direction3] #finally move the third coordinate
    createpipes(branchpipes,secondpoint,thirdpoint,temp,None,"branch",totalheat) #make a pipe between the second and third points
    temp.setchild(branchpipes[-1])
    temp=branchpipes[-1]

    createpipes(branchpipes,thirdpoint,point3,temp,headerpipes[headerb],"branch",totalheat) #finally connect to the other header pipe
    temp.setchild(branchpipes[-1]) #and do the last parent/child of branch pipes

    for i in components: #the service pipes connect each component
        shortestdistance = None #each component connects to the branch pipe closest to itself
        for ii in branchpipes: #so we need to check each branch pipe
            connectionpoint = findclosestpoint(i.location,ii.start,ii.end) #use the findclosestpoint function
            pipelength = distance(i.location,connectionpoint) #and the determine the distance between the two points
            if shortestdistance == None or pipelength < shortestdistance: #system to find the closest point to connect to
                shortestdistance = pipelength
                connectedpipe = ii
                connectionlocation = connectionpoint
        #create pipes necessary to connect the branch pipe to the component, inheriting the component as the last child in the system and the component's heat load
        createpipes(servicepipes,connectionlocation,i.location,connectedpipe,i,"service",i.heat)

    headerpipes[headera].makejoints() #run the recursive function to add the fittings at each intersection

    weight = [] #make a list for all of the weights
    headerpipes[headera].getweight(weight) #run the recursive function to return up all of the element's weights
    weight = np.sum(np.array(weight)) #add up all of the weights

    pressure = [] #make a list for all of the pressures
    for i in components: #calculate the pressure in each service pipe system
        i.getpressure(pressure) #run the recursive algorithm to find the pressure of the service pipes

    firstbranchpipe = headerpipes[headera].children[0].children[0] #remember the branch pipe off of headera
    firstbranchpipe.branchpressure(pressure,firstbranchpipe.mdot) #run the function to get all of the pressures of each section of branch pipe
    pressure = np.sum(np.array(pressure)) #add up all of the pressures
        
    # print(str(int(weight))+" kg") #print the weight of the system
    # print(str(int(pressure/1000))+" kPa") #print the pressure of the system
    # print("Weight: " + str(weight/(weight+pressure)) + ", pressure: " + str(pressure/(weight+pressure)))
    # return weight, pressure, (optimizationfactor * weight/(weight+pressure) + optimizationfactor2 * pressure/(weight+pressure))
    # return weight, pressure, (optimizationfactor * weight + optimizationfactor2 * pressure)
    #we save the first output as something to compare the later results to, to get an optimization factor slider that's adjusted to the scale of kg and pa for the specific model
    if firstweight == None and firstpressure == None:
        return weight, pressure, (optimizationfactor * weight/weight + optimizationfactor2 * pressure/pressure)
    else:
        return weight, pressure, (optimizationfactor * weight/firstweight + optimizationfactor2 * pressure/firstpressure) #otherwise we output weight and pressure compared to the first rate and pressure

tuningfactors = [detail,detail,detail] #this is a list that will change as we switch the direction of optimization
directions = [direction1,direction2,direction1] #this is a list of directions to move each movable location in the branch pipe

moreeffectiveway = None #this is to remember if it's better to go across and then down or down and then across
firstweight = None #this is to remember the first run overall's results to feed into the scoring system in later results
firstpressure = None #this too

pointorders = [[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]] #list of the different possible orders for each point to be moved in
if advancedoptimization:
    numorders = 6
else:
    numorders = 1

for i in range(2): #run twice, one for the branch pipes going over and then down, the other for the pipes to go down and then over
    headera=i #which header do we move from

    if headera == 0: #sets the other header
        headerb = 1
    if headera == 1:
        headerb = 0

    #these two groups are groupings of points in 3d space, divided along the axis with least variance
    groupamidpoint = findmidpoint(groupa) #find the midpoint of each group
    headeraconnection = findclosestpoint(groupamidpoint,headerpipes[headera].start,headerpipes[headera].end) #and find the closest point on the header pipe to that midpoint
    groupbmidpoint = findmidpoint(groupb)
    headerbconnection = findclosestpoint(groupbmidpoint,headerpipes[headerb].start,headerpipes[headerb].end)

    branchpipes = [] #clear all the lists and variables that don't carry over
    servicepipes = []
    tees = []
    bends = []
    for iiii in headerpipes:
        iiii.children = []
    for iiii in components:
        iiii.parent = None
    weight = 0
    pressure = 0
    
    totalweight, totalpressure, lastscore = runprogram(headeraconnection,midpoint,headerbconnection) #run the program one time based on the determined path for the branch pipes
    if firstweight == None:
        firstweight = totalweight #only on the first pass remember these two outputs
    if firstpressure == None:
        firstpressure = totalpressure
    # print(str(int(totalweight))+" kg") #print the weight of the system
    # print(str(int(totalpressure/1000))+" kPa") #print the pressure of the system
    # print("score: " + str(int(lastscore)))
    # print("")

    if showfirstbranchpipes:
        #plot each branch pipe in lighter/darker red
        for i in range(len(branchpipes)):
            if i*vibrancy/len(branchpipes) > vibrancy/2:
                color = (i/len(branchpipes)-(1-vibrancy/2),i/len(branchpipes)-(1-vibrancy/2),1)
            else:
                color = (0,0,(1-vibrancy/2)+i*vibrancy/len(branchpipes))
            if branchpipes[i].lit:
                axis.plot3D([branchpipes[i].startx,branchpipes[i].endx],[branchpipes[i].starty,branchpipes[i].endy],[branchpipes[i].startz,branchpipes[i].endz], c=color, linewidth=branchpipes[i].diameter*linewidthmultiplier)

    tuningpoints = [list(headeraconnection),list(midpoint),list(headerbconnection)] #these are the three points that we can adjust to change our piping system

    scale = distance(headeraconnection,headerbconnection) #getting a scale of the system to make the program scalable

    for order in range(numorders): #testing each possible order for each point to be moved in
        for ii in pointorders[order]: #run once for each point we can adjust
            for iii in range(int(furthestmove/detail)): #run enough to be able to span furthestmove * the distance between each header, set at 5 by default
                branchpipes = [] #clear all the lists and variables that don't carry over
                servicepipes = []
                tees = []
                bends = []
                for iiii in headerpipes:
                    iiii.children = []
                for iiii in components:
                    iiii.parent = None
                weight = 0
                pressure = 0

                tuningpoints[ii][directions[ii]] = tuningpoints[ii][directions[ii]] + tuningfactors[ii] * scale #change the point we are focused on in the direction it can move by the tuning factor adjusted for the scale

                totalweight, totalpressure, score = runprogram(tuningpoints[0],tuningpoints[1],tuningpoints[2]) #rerun the program

                if score > lastscore: #if the score starts increasing, switch the direction that we move the point
                    tuningfactors[ii] = tuningfactors[ii]*(-1)
                    # print("switched")
                if score < lastscore: #if the score is a new lowest, update the lowest
                    lastscore = score
                    # print("improved")
        if moreeffectiveway == None: #keep track of which way is the best, across + down or down + across
            moreeffectiveway = []
            moreeffectiveway.append(branchpipes)
            moreeffectiveway.append(servicepipes)
            moreeffectiveway.append(tees)
            moreeffectiveway.append(bends)
            moreeffectiveway.append(totalweight)
            moreeffectiveway.append(totalpressure)
            moreeffectiveway.append(score)
        elif score < moreeffectiveway[6]: #if the second way is better, remember that one
            moreeffectiveway[0] = branchpipes
            moreeffectiveway[1] = servicepipes
            moreeffectiveway[2] = tees
            moreeffectiveway[3] = bends
            moreeffectiveway[4] = totalweight
            moreeffectiveway[5] = totalpressure
            moreeffectiveway[6] = score

    # print(str(int(totalweight))+" kg") #print the weight of the system
    # print(str(int(totalpressure/1000))+" kPa") #print the pressure of the system
    # print("score: " + str(int(score)))
    # print("")

branchpipes = moreeffectiveway[0] #reassign the lists from the stored information
servicepipes = moreeffectiveway[1]
tees = moreeffectiveway[2]
bends = moreeffectiveway[3]
totalweight = moreeffectiveway[4]
totalpressure = moreeffectiveway[5]
score = moreeffectiveway[6]

print(str(int(totalweight))+" kg") #print the weight of the system
print(str(int(totalpressure/1000))+" kPa") #print the pressure of the system
# print("score: " + str(int(score)))
# print("")
    






#visualization:

#formatted lists of all of the components locations, and each group
# componentlocations = [[row.x for row in components],[row.y for row in components],[row.z for row in components]]
# groupalocations = [[row.x for row in groupa],[row.y for row in groupa],[row.z for row in groupa]]
# groupblocations = [[row.x for row in groupb],[row.y for row in groupb],[row.z for row in groupb]]

#plotting those groups
# axis.scatter(componentlocations[0], componentlocations[1], componentlocations[2], c="black")
# axis.scatter(groupalocations[0], groupalocations[1], groupalocations[2], c="b")
# axis.scatter(groupblocations[0], groupblocations[1], groupblocations[2], c="r")

#plotting the midpoints of the groups
# axis.scatter(midpoint[0], midpoint[1], midpoint[2], c="r")
#plotting the normal vector
# axis.scatter(midpoint[0]+totaldeltax/totaldeltay, midpoint[1]+totaldeltay/totaldeltay, midpoint[2]+totaldeltaz/totaldeltay, c="g")

#plotting the plane
# axis.plot_surface(planex,planey,planez, alpha=0.5)

#plotting the headerpipes and their points
# axis.plot3D([headerpipes[0].startx,headerpipes[0].endx],[headerpipes[0].starty,headerpipes[0].endy],[headerpipes[0].startz,headerpipes[0].endz], c="g")
# axis.plot3D([headerpipes[1].startx,headerpipes[1].endx],[headerpipes[1].starty,headerpipes[1].endy],[headerpipes[1].startz,headerpipes[1].endz], c="g")
# axis.scatter(headerpipes[0].startx,headerpipes[0].starty,headerpipes[0].startz, c="g")
# axis.scatter(headerpipes[1].startx,headerpipes[1].starty,headerpipes[1].startz, c="y")

#plotting each group's midpoint
# axis.scatter(groupamidpoint[0],groupamidpoint[1],groupamidpoint[2], c="pink")
# axis.scatter(headeraconnection[0],headeraconnection[1],headeraconnection[2], c="purple")
# axis.scatter(groupbmidpoint[0],groupbmidpoint[1],groupbmidpoint[2], c="b")
# axis.scatter(headerbconnection[0],headerbconnection[1],headerbconnection[2], c="r")

#this is for a color gradient system
# vibrancy = 1

#plot each branch pipe in different shades of red
# for i in range(len(branchpipes)):
#     if i*vibrancy/len(branchpipes) > vibrancy/2:
#         color = (1,i/len(branchpipes)-(1-vibrancy/2),i/len(branchpipes)-(1-vibrancy/2))
#     else:
#         color = ((1-vibrancy/2)+i*vibrancy/len(branchpipes),0,0)
#     axis.plot3D([branchpipes[i].startx,branchpipes[i].endx],[branchpipes[i].starty,branchpipes[i].endy],[branchpipes[i].startz,branchpipes[i].endz], c=color)

#plot each service pipe in different shades of blue
# for i in range(len(servicepipes)):
#     if i*vibrancy/len(servicepipes) > vibrancy/2:
#         color = (i/len(servicepipes)-(1-vibrancy/2),i/len(servicepipes)-(1-vibrancy/2),1)
#     else:
#         color = (0,0,(1-vibrancy/2)+i*vibrancy/len(servicepipes))
#     axis.plot3D([servicepipes[i].startx,servicepipes[i].endx],[servicepipes[i].starty,servicepipes[i].endy],[servicepipes[i].startz,servicepipes[i].endz], c=color)

#similar system as the above one, but used for a later version of my code

if showheaderpipes:
    #plot the header pipes
    if headerpipes[0].lit: #only plot anything if its weight has been calculated, part of debugging the parent/child relationships and recursion
        axis.plot3D([headerpipes[0].startx,headerpipes[0].endx],[headerpipes[0].starty,headerpipes[0].endy],[headerpipes[0].startz,headerpipes[0].endz], c="g")
    if headerpipes[1].lit:
        axis.plot3D([headerpipes[1].startx,headerpipes[1].endx],[headerpipes[1].starty,headerpipes[1].endy],[headerpipes[1].startz,headerpipes[1].endz], c="g")

if showbranchpipes:
    #plot each branch pipe in lighter/darker red
    for i in range(len(branchpipes)):
        if i*vibrancy/len(branchpipes) > vibrancy/2: #this fills in the middle [vibrancy] of the color spectrum from 00 to FF with a color gradient
            color = (1,i/len(branchpipes)-(1-vibrancy/2),i/len(branchpipes)-(1-vibrancy/2)) #and it does this with even steps, not just 1 shade
        else: #starting from dark
            color = ((1-vibrancy/2)+i*vibrancy/len(branchpipes),0,0)
        if branchpipes[i].lit:
            axis.plot3D([branchpipes[i].startx,branchpipes[i].endx],[branchpipes[i].starty,branchpipes[i].endy],[branchpipes[i].startz,branchpipes[i].endz], c=color, linewidth=branchpipes[i].diameter*linewidthmultiplier) #color and diameter shown

if showservicepipes:
    #plot each service pipe in lighter/darker blue
    for i in range(len(servicepipes)):
        if i*vibrancy/len(servicepipes) > vibrancy/2:
            color = (i/len(servicepipes)-(1-vibrancy/2),i/len(servicepipes)-(1-vibrancy/2),1)
        else:
            color = (0,0,(1-vibrancy/2)+i*vibrancy/len(servicepipes))
        if servicepipes[i].lit:
            axis.plot3D([servicepipes[i].startx,servicepipes[i].endx],[servicepipes[i].starty,servicepipes[i].endy],[servicepipes[i].startz,servicepipes[i].endz], c=color, linewidth=servicepipes[i].diameter*linewidthmultiplier)

if showfittings:
    #plot each tee
    for i in tees:
        if i.lit:
            axis.scatter(i.x, i.y, i.z, c="orange")
    #plot each bend
    for i in bends:
        if i.lit:
            axis.scatter(i.x, i.y, i.z, c="pink")

#plot each component
if showcomponents:
    for i in components:
        # if i.lit:
        #     axis.scatter(i.x, i.y, i.z, c="black")
        axis.scatter(i.x, i.y, i.z, c="black")
        if showtext:
            axis.text(i.x, i.y, i.z, str(round(i.parent.flowrategpm,2))+ " gpm\n" + str(round(i.parent.diameter/0.3048*12,2))+"\", "+str(round(i.parent.v/0.3048,2))+" ft/s", size="x-small") #and label some of that component's service pipe's stats

#label the stats of the first section of the branch pipes
if showtext:
    axis.text(branchpipes[0].startx, branchpipes[0].starty, branchpipes[0].startz, str(round(branchpipes[0].flowrategpm,2))+ " gpm\n" + str(round(branchpipes[0].diameter/0.3048*12,2))+"\", "+str(round(branchpipes[0].v/0.3048,2))+" ft/s", size="x-small")

#label the axis
axis.set_xlabel('x')
axis.set_ylabel('y')
axis.set_zlabel('z')

#plot
plt.show()