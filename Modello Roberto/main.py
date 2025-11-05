# HHC3 (c) R Montemanni 2025
# arguments:
# 1. input file
# 2. max time

# funziona solo se departure and arrival coincidono per ogni caregiver

from ortools.sat.python import cp_model
import gc, math, sys, random, time, json
import numpy as np


class VarArraySolutionPrinter(cp_model.CpSolverSolutionCallback):
   def __init__(self, variables):
      cp_model.CpSolverSolutionCallback.__init__(self)
      self.best = 9999999999

   def on_solution_callback(self):
      if self.ObjectiveValue() < self.best:
         global best_time
         best_time = self.WallTime()
         self.best = self.ObjectiveValue()


def main(argv):
   global best_time
   best_time = 0
   print(argv)
   maxtime = int(argv[1])
   if len(argv) > 2:
      inisol = 1
   else:
      inisol = 0
   threshold = -14
   f = open(argv[0])
   data = json.load(f)
   m_numNodes = len(data['patients']) + len(data['terminal_points'])
   m_numVehicles = len(data['caregivers'])
   m_numSkills = len(data['services'])
   numact = 0
   for i in data['patients']:
      if len(i['required_services']) > 1:
         numact = numact + 1
   breakers = 0
   for i in data['caregivers']:
      if i['lunch_break'] == True:
         breakers = breakers + 1
   m_numNodes = m_numNodes + numact + breakers
   r = [0 for w in range(m_numNodes)]  #
   cd = [-1414 for w in range(m_numNodes)]  #
   a = [[0 for z in range(m_numSkills)] for w in range(m_numVehicles)]  #
   xc = [0 for z in range(m_numNodes)]  #
   yc = [0 for z in range(m_numNodes)]  #
   d = [[0 for z in range(m_numNodes)] for w in range(m_numNodes)]  #
   p = [[[0 for z in range(m_numSkills)] for w in range(m_numVehicles)] for ww in range(m_numNodes)]  #
   mind = [0 for z in range(m_numNodes)]  #
   maxd = [0 for z in range(m_numNodes)]  #
   ind = [0 for z in range(m_numNodes)]  ##
   pm = [0 for z in range(m_numNodes)]  #
   mp = [0 for z in range(m_numNodes)]  #
   pl = [0 for w2 in range(m_numVehicles)]
   nt = [0 for z in range(m_numNodes)]  ##
   e = [[0 for w in range(4)] for z in range(m_numNodes)]  ##
   l = [[0 for w in range(4)] for z in range(m_numNodes)]  ##
   mdc = [0 for z in range(m_numVehicles)]  #
   bre = [0 for z in range(m_numVehicles)]  #
   ec = [0 for z in range(m_numNodes)]  #
   lc = [0 for z in range(m_numNodes)]  #
   cover = [[0 for z in range(m_numNodes)] for w in range(m_numVehicles)]
   incomp = [[0 for z in range(m_numVehicles)] for w in range(m_numNodes)]
   preferred = [[0 for z in range(m_numVehicles)] for w in range(m_numNodes)]
   optional = [0 for z in range(m_numNodes)]
   m_numNodes = m_numNodes - numact - breakers
   sconta = m_numNodes + numact
   posact = m_numNodes
   ndepot = len(data['terminal_points'])
   for i in data['terminal_points']:
      idx = int(i['id'][1:])
      ind[idx] = i['distance_matrix_index']
      xc[idx] = i['location'][0]
      yc[idx] = i['location'][1]
   nt[0] = 1
   e[0] = 0
   l[0] = 600
   if data['metadata']['cost_components']['travel_time'] == "HARD": data['metadata']['cost_components'][
      'travel_time'] = 99999
   if data['metadata']['cost_components']['total_tardiness'] == "HARD": data['metadata']['cost_components'][
      'total_tardiness'] = 99999
   if data['metadata']['cost_components']['highest_tardiness'] == "HARD": data['metadata']['cost_components'][
      'highest_tardiness'] = 99999
   if data['metadata']['cost_components']['total_waiting_time'] == "HARD": data['metadata']['cost_components'][
      'total_waiting_time'] = 99999
   if data['metadata']['cost_components']['total_extra_time'] == "HARD": data['metadata']['cost_components'][
      'total_extra_time'] = 99999
   if data['metadata']['cost_components']['max_idle_time'] == "HARD": data['metadata']['cost_components'][
      'max_idle_time'] = 99999
   if data['metadata']['cost_components']['caregiver_preferences'] == "HARD": data['metadata']['cost_components'][
      'caregiver_preferences'] = 99999
   if data['metadata']['cost_components']['optional_patients'] == "HARD": data['metadata']['cost_components'][
      'optional_patients'] = 99999
   if data['metadata']['cost_components']['missed_lunch_break'] == "HARD": data['metadata']['cost_components'][
      'missed_lunch_break'] = 99999
   for i in data['services']:
      idx = int(i['id'][1:]) - 1
      for j in range(1, m_numNodes + numact + breakers):
         for k in range(m_numVehicles):
            p[j][k][idx] = -14  # int(i['default_duration'])
   for i in data['patients']:
      idx = int(i['distance_matrix_index'])
      pm[int(i['id'][1:])] = idx
      mp[idx] = int(i['id'][1:])
      nt[idx] = len(i['time_windows'])
      if nt[idx] > 4: print("increase the number of time windows");exit(14)
      if i['optional'] == True: optional[idx] = 1
      for k in range(nt[idx]):
         e[idx][k] = i['time_windows'][k]['start']
         l[idx][k] = i['time_windows'][k]['end']
      old = -1
      if len(i['required_services']) > 1:
         cd[idx] = posact
         cd[posact] = -idx
         if i['optional'] == True: optional[posact] = 1
         nt[posact] = len(i['time_windows'])
         if nt[posact] > 4: print("increase the number of time windows");exit(14)
         for k in range(nt[posact]):
            e[posact][k] = int(i['time_windows'][k]['start'])
            l[posact][k] = i['time_windows'][k]['end']
         mp[posact] = int(i['id'][1:])
         posact = posact + 1
      for j in i['required_services']:
         if old == -1:
            r[idx] = int(j['service'][1:])
         else:
            r[cd[idx]] = int(j['service'][1:])
         for k in range(m_numVehicles):
            if old == -1:
               p[idx][k][int(j['service'][1:])] = int(j['duration'])
            else:
               p[posact - 1][k][int(j['service'][1:])] = int(j['duration'])
         old = int(j['service'][1:])
      if 'incompatible_caregivers' in i:
         for j in i['incompatible_caregivers']:
            incomp[idx][int(j[1:]) - 1] = 1
            if cd[idx] > 0: incomp[posact - 1][int(j[1:]) - 1] = 1
      if 'preferred_caregivers' in i:
         for j in i['preferred_caregivers']:
            preferred[idx][int(j[1:]) - 1] = 1
            if cd[idx] > 0:
               preferred[posact - 1][int(j[1:]) - 1] = 1
      else:
         for j in range(m_numVehicles):
            preferred[idx][j] = 1
            if cd[idx] > 0:
               preferred[posact - 1][j] = 1
      if cd[idx] > 0 and len(i['synchronization']) > 0:
         if i['synchronization']['type'] == "independent":
            mind[idx] = -99999
            maxd[idx] = 99999
         if i['synchronization']['type'] == "simultaneous":
            mind[idx] = 0
            maxd[idx] = 0
         if i['synchronization']['type'] == "sequential":
            mind[idx] = int(i['synchronization']['distance']['min'])
            maxd[idx] = int(i['synchronization']['distance']['max'])
   for i in data['caregivers']:
      if i['lunch_break'] == True:
         bre[int(i['id'][1:]) - 1] = 1
         cover[int(i['id'][1:]) - 1][sconta] = 1
         optional[sconta] = 2
         p[sconta][int(i['id'][1:]) - 1][0] = data['lunch_breaks']['min_duration']
         nt[sconta] = 1
         preferred[sconta][int(i['id'][1:]) - 1] = 1
         for j in range(m_numVehicles):
            if j != int(i['id'][1:]) - 1:
               incomp[sconta][j] = 1
         pl[int(i['id'][1:]) - 1] = sconta
         e[sconta][0] = data['lunch_breaks']['start']
         l[sconta][0] = data['lunch_breaks']['end']
         if data['metadata']['time_window_met'] == "at_service_end":
            l[sconta][0] = l[sconta][0] - data['lunch_breaks']['min_duration']
         sconta = sconta + 1
      if 'abilities' in i:
         for j in i['abilities']:
            a[int(i['id'][1:]) - 1][int(j[1:])] = 1
      mdc[int(i['id'][1:]) - 1] = ind[int(i['departing_point'][1:])]
      for j in i['working_shift']:
         ec[int(i['id'][1:]) - 1] = i['working_shift']['start']
         lc[int(i['id'][1:]) - 1] = i['working_shift']['end']
   idx = 0
   for i in data['distances']:
      for j in range(m_numNodes):
         d[idx][j] = i[j]
         if cd[idx] > 0:
            d[cd[idx]][j] = i[j]
            if cd[j] > 0:
               d[cd[idx]][cd[j]] = i[j]
         if cd[j] > 0:
            d[idx][cd[j]] = i[j]
      idx = idx + 1
   f.close
   # input('')
   for v in range(m_numVehicles):
      for i in range(m_numNodes + numact):
         if i == 0: cover[v][i] = 1
         if int(a[v][r[i]]) and incomp[i][v] == 0:  ## imcompatibilita'
            cover[v][i] = 1
   m_numNodes = m_numNodes + numact + breakers
   del xc
   del yc
   gc.collect()
   if data['metadata']['time_window_met'] == "at_service_end":
      for i in range(1, m_numNodes - breakers):
         for j in range(nt[i]):
            l[i][j] = l[i][j] - p[i][0][r[i]]
   unno = time.time()
   model = cp_model.CpModel()
   x = [[[0 for w in range(m_numVehicles)] for w2 in range(m_numNodes)] for w3 in range(m_numNodes)]
   tl = [0 for w2 in range(m_numVehicles)]
   cw = [0 for w2 in range(m_numNodes)]
   t = [0 for w2 in range(m_numNodes)]
   vv = [0 for w2 in range(m_numNodes)]
   ti = [[0 for w in range(4)] for w2 in range(m_numNodes)]
   w = [0 for w2 in range(m_numVehicles)]
   met = [0 for z in range(m_numVehicles)]
   fw = [0 for z in range(m_numVehicles)]
   z = [0 for z in range(m_numNodes)]
   visited = [0 for w2 in range(m_numNodes)]
   # lw=[0 for z in range(m_numVehicles)]
   s1 = list()
   s2 = list()
   s3 = list()
   s4 = list()
   s5 = list()
   s3b = list()
   s444 = list()
   s444a = list()
   ss3 = list()
   Tmax = model.NewIntVar(0, M, 'Tmax')
   Hmax = model.NewIntVar(0, M, 'Hmax')
   realv = model.NewIntVar(0, M, 'realv')
   for i in range(m_numNodes):
      if (i >= ndepot):
         cw[i] = model.NewIntVar(0, M, 'cw[%i]' % (i))
      else:
         cw[i] = 0
   for i in range(m_numVehicles):  ## time windows
      met[i] = model.NewIntVar(0, M, 'met[%i]' % (i))
      tl[i] = model.NewIntVar(0, M, 'tl[%i]' % (i))  # lunch
      if bre[i] == 0: model.Add(tl[i] == 0)
      s1.append(data['metadata']['cost_components']['travel_time'] * tl[i])
      # lw[i]=model.NewIntVar(0,(lc[v]-ec[v]),'lw[%i]'%(i))
      s444.append(data['metadata']['cost_components']['total_extra_time'] * met[i])
   for i in range(m_numNodes):
      if i == 0 or i >= ndepot:
         for j in range(m_numNodes):
            if j == 0 or j >= ndepot:
               for v in range(m_numVehicles):
                  if (cover[v][i] == 0 or cover[v][j] == 0) and (i != j):
                     x[i][j][v] = 0
                  else:
                     if i == j and not cover[v][i]:
                        x[i][i][v] = 1
                     else:
                        x[i][j][v] = model.NewBoolVar('x[%i %i %i]' % (i, j, v))
                        if i != 0 and i == j and preferred[i][v] == 0 and i < m_numNodes - breakers: s3.append(
                           data['metadata']['cost_components']['caregiver_preferences'] * x[i][i][v].Not())
                        uno = i
                        due = j
                        if i == 0: uno = mdc[v]
                        if j == 0: due = mdc[v]
                        # print(i,j,v,float(d[uno][due]))
                        s1.append(data['metadata']['cost_components']['travel_time'] * d[uno][due] * x[i][j][v])
                  if i == j and pl[v] == i and optional[i] == 2:
                     s5.append(data['metadata']['cost_components']['missed_lunch_break'] * x[i][i][v])
   for i in range(m_numNodes):
      if i == 0 or i >= ndepot:
         for j in range(m_numNodes):
            if j == 0 or j >= ndepot:
               for v in range(m_numVehicles):
                  uno = i
                  due = j
                  if i == 0: uno = mdc[v]
                  if j == 0: due = mdc[v]
                  if pl[v] > 0 and j == pl[v]:  # lunch
                     for k in range(m_numNodes):
                        tre = k
                        if k == 0: tre = mdc[v]
                        model.Add(tl[v] == d[uno][tre]).OnlyEnforceIf(x[i][j][v], x[j][k][v])
         t[i] = model.NewIntVar(0, M, 't[%i]' % (i))  # 9
         if i >= ndepot:
            vv[i] = model.NewBoolVar('vv[%i]' % (i))
            if optional[i] != 1: model.Add(vv[i] == 0)
            if i < m_numNodes - breakers - numact:
               s4.append(data['metadata']['cost_components']['optional_patients'] * vv[i])
            z[i] = model.NewIntVar(0, int(M), 'z[%i]' % (i))
            s2.append(z[i])
            s3b.append(data['metadata']['cost_components']['total_tardiness'] * z[i])
            ss3.append(z[i])
         st = list()
         if i >= ndepot:
            for j in range(nt[i]):
               ti[i][j] = model.NewBoolVar('ti[%i %i]' % (i, j))  # new
               model.Add(t[i] >= e[i][j]).OnlyEnforceIf(ti[i][j])  # new
               if i < m_numNodes - breakers:
                  model.Add(t[i] <= l[i][j] + z[i]).OnlyEnforceIf(ti[i][j])  # new
               else:
                  model.Add(t[i] <= l[i][j]).OnlyEnforceIf(ti[i][j])  # new
               st.append(ti[i][j])  # new
            if optional[i] > 0:
               model.Add(sum(st) + vv[i] == 1)
            else:
               model.Add(sum(st) == 1)
   # input('')
   model.AddMaxEquality(Tmax, s2)

   for i in range(1, ndepot):
      for j in range(m_numNodes):
         if i >= ndepot and (j == 0 or j >= ndepot):
            for v in range(m_numVehicles):
               if i == j:
                  x[i][j][v] == 1
               else:
                  x[i][j][v] == 0;x[j][i][v] == 0
   sxx2 = list()
   for i in range(ndepot, m_numNodes):
      sxx2.append(data['metadata']['cost_components']['total_waiting_time'] * cw[i])
   for v in range(m_numVehicles):
      w[v] = model.NewIntVar(0, M, 'w[%i]' % (i))
      s = list()
      s2 = list()
      for i in range(m_numNodes):
         if cover[v][i] and (i == 0 or i >= ndepot):
            for j in range(m_numNodes):
               if cover[v][j] and i != j and (j == 0 or j >= ndepot):
                  uno = i
                  due = j
                  if i == 0: uno = mdc[v]
                  if j == 0: due = mdc[v]
                  s.append((p[i][v][r[i]] + d[uno][due]) * x[i][j][v])
                  # print(i,v,p[i][v][r[i]])
      model.Add(w[v] == sum(s) + tl[v])
      model.Add(Hmax >= int(lc[v]) - int(ec[v]) + met[v] - sum(s) - tl[v])
   model.Minimize(
      sum(s1) + data['metadata']['cost_components']['highest_tardiness'] * Tmax + sum(s3b) + sum(sxx2) + sum(s444) +
      data['metadata']['cost_components']['max_idle_time'] * Hmax + sum(s3) + sum(s4) + sum(s5))  # 1 2 3
   # print(sum(sxx2));input('')

   for v in range(m_numVehicles):
      for i in range(m_numNodes):
         if i == 0 or i >= ndepot:
            if cover[v][i]:
               si = list()
               so = list()
               for j in range(m_numNodes):
                  if cover[v][j] and i != j and (j == 0 or j >= ndepot):
                     si.append(x[j][i][v])
                     so.append(x[i][j][v])
               model.Add(sum(si) == sum(so))  # 5 6
               model.Add(sum(si) + x[i][i][v] == 1)  # !!!
   for i in range(m_numNodes):
      if i == 0 or i >= ndepot:
         if cd[i] > 0:
            for j in range(nt[i]):
               model.Add(ti[cd[i]][j] == ti[i][j])
            model.Add(t[cd[i]] - t[i] >= int(float(mind[i])))  # 11
            model.Add(t[cd[i]] - t[i] <= int(float(maxd[i])))  # 12
         if i >= ndepot:
            for v in range(m_numVehicles):  # extra
               model.AddImplication(x[0][0][v], x[i][i][v])
         for j in range(0, m_numNodes):
            if i != j and (j == 0 or j >= ndepot):
               for v in range(m_numVehicles):
                  if cover[v][j] and i == 0 and j != 0:
                     if j == pl[v]:
                        model.Add(int(ec[v]) + cw[j] + d[mdc[v]][j] + tl[v] <= t[j]).OnlyEnforceIf(
                           x[0][j][v])  # e !!! Qui per primo intervallo
                     else:
                        model.Add(int(ec[v]) + cw[j] + d[mdc[v]][j] <= t[j]).OnlyEnforceIf(
                           x[0][j][v])  # e !!! Qui per primo intervallo
                  if cover[v][i] and cover[v][j] and i != 0 and j != 0:
                     if j == pl[v]:
                        model.Add(t[i] + p[i][v][r[i]] + tl[v] + cw[j] == t[j]).OnlyEnforceIf(x[i][j][v])  # a
                     else:
                        model.Add(t[i] + p[i][v][r[i]] + d[i][j] + cw[j] == t[j]).OnlyEnforceIf(x[i][j][v])  # a
   for v in range(m_numVehicles):
      i = 0
      for j in range(m_numNodes):
         if j == 0 or j >= ndepot:
            if cover[v][j] and i != j:
               model.Add(met[v] >= t[j] + p[j][v][r[j]] + d[j][mdc[v]] - lc[v]).OnlyEnforceIf(x[j][i][v])  # d
   for i in range(ndepot, m_numNodes):
      s1 = list()
      for v in range(m_numVehicles):  # extra
         if cover[v][i] == 1:
            s1.append(x[i][i][v].Not())
      if optional[i] > 0:
         model.Add(sum(s1) + vv[i] == 1)
      if optional[i] == 0:
         model.Add(sum(s1) == 1)
   for v in range(m_numVehicles):  # doppia visita
      for i in range(ndepot, m_numNodes - numact):
         if cd[i] > 0 and cover[v][i] and cover[v][cd[i]]: model.AddAtLeastOne([x[i][i][v], x[cd[i]][cd[i]][v]])
   # del data
   if inisol:
      xv = [[[0 for w in range(m_numVehicles)] for w2 in range(m_numNodes)] for w3 in range(m_numNodes)]
      # tv = [0 for w2 in range(m_numNodes)]
      # zv = [0 for w2 in range(m_numNodes)]
      print("Retrieving solution")
      f = open(argv[2])
      data = json.load(f)
      for i in data['routes']:
         idx = int(i['caregiver_id'][1:])
         old = 0
         if 'locations' in i:
            for j in i['locations']:
               pat = pm[int(j['patient'][1:])]
               ser = int(j['service'][1:])
               if r[pat] == ser:
                  patt = pat
               else:
                  patt = int(abs(cd[pat]))
               xv[old][patt][idx] = 1
               xv[patt][patt][idx] = 0
               old = patt
         xv[old][0][idx] = 1
         xv[0][0][idx] = 0
         if old == 0: xv[0][0][idx] = 1
      f.close()
      if threshold > 0:
         st = list()
         for i in range(1, m_numNodes):
            for j in range(1, m_numNodes):
               for v in range(m_numVehicles):
                  if i != j and not ((cover[v][i] == 0 or cover[v][j] == 0) and (i != j)) and not (
                          i == j and not cover[v][i]) and xv[i][j][v] > 0.5:
                     st.append(x[i][j][v])
         # model.Add(sum(st)>=int(len(st)*threshold/100))
      for i in range(m_numNodes):
         for j in range(m_numNodes):
            for v in range(m_numVehicles):
               if (cover[v][i] == 0 or cover[v][j] == 0) and (i != j):
                  i = i
               else:
                  if i == j and not cover[v][i]:
                     i = i
                  else:
                     if xv[i][j][v]:
                        uno = i
                        due = j
                        if i == 0: uno = mdc[v]
                        if j == 0: due = mdc[v]
                        model.AddHint(x[i][j][v], xv[i][j][v])
   del a
   # del mind
   # del maxd
   duue = time.time()
   # del e
   # del l
   gc.collect()
   solver = cp_model.CpSolver()
   solver.parameters.random_seed = int(random.random() * 1000)
   solver.parameters.max_time_in_seconds = maxtime
   solver.parameters.fix_variables_to_their_hinted_value = True
   solver.parameters.log_search_progress = True
   if inisol:
      status = solver.Solve(model)
      tre = time.time()
      for i in range(m_numNodes):
         if i == 0 or i >= ndepot:
            model.AddHint(t[i], solver.Value(t[i]))
      best_cost = solver.ObjectiveValue()
   start_time = time.time()
   solver.parameters.fix_variables_to_their_hinted_value = False
   # solver.parameters.fix_variables_to_their_hinted_value=True #!!!
   solver.parameters.log_search_progress = True
   status = solver.Solve(model, VarArraySolutionPrinter([]))
   best = 999999999999999
   if str(solver.StatusName(status)) != 'UNKNOWN':
      pre = {}
      pre2 = {}
      aoo = 0
      cc = 0
      dd = 0
      ee = 0
      ff = 0
      gg = 0
      hh = 0
      for v in range(m_numVehicles):
         gg = gg + solver.Value(met[v])
         if pl[v] > 0 and solver.Value(x[pl[v]][pl[v]][v]) > 0.5:
            cc = cc + 1
      for i in range(m_numNodes):
         aoo = aoo + solver.Value(cw[i])
      for i in range(m_numNodes - breakers - numact):
         if optional[i] == 1 and solver.Value(vv[i]) > 0.5:
            dd = dd + 1
      for i in range(ndepot, m_numNodes - breakers):
         for v in range(m_numVehicles):
            if solver.Value(x[i][i][v]) < 0.5 and preferred[i][v] == 0:
               hh = hh + 1
      for i in range(m_numNodes):
         if i >= ndepot and i < m_numNodes - breakers:
            ff = ff + solver.Value(z[i])
         if i == 0 or i >= ndepot:
            for j in range(m_numNodes):
               if j == 0 or j >= ndepot:
                  for v in range(m_numVehicles):
                     uno = i
                     due = j
                     if i == 0: uno = mdc[v]
                     if j == 0: due = mdc[v]
                     if i != j:
                        ee = ee + d[uno][due] * solver.Value(x[i][j][v])
                        # if solver.Value(x[i][j][v])>0.5:
                        #   print(i,j,v,d[uno][due])
      for v in range(m_numVehicles):
         if bre[v]:
            ee = ee + solver.Value(tl[v])
            # print(v,solver.Value(tl[v]))
      weighted = 0
      if 'travel_time' in data['metadata']['cost_components']:
         pre["travel_time"] = (int(ee))
         pre2["travel_time"] = (int(ee)) * data['metadata']['cost_components']['travel_time']
         weighted += (int(ee)) * (data['metadata']['cost_components']['travel_time'])
      else:
         pre2["travel_time"] = 0
      if 'highest_tardiness' in data['metadata']['cost_components']:
         pre["highest_tardiness"] = (int(solver.Value(Tmax)))
         pre2["highest_tardiness"] = (int(solver.Value(Tmax))) * (
            data['metadata']['cost_components']['highest_tardiness'])
         weighted += (int(solver.Value(Tmax))) * (data['metadata']['cost_components']['highest_tardiness'])
      else:
         pre2["highest_tardiness"] = 0
      if 'total_tardiness' in data['metadata']['cost_components']:
         pre["total_tardiness"] = (int(ff))
         pre2["total_tardiness"] = (int(ff)) * (data['metadata']['cost_components']['total_tardiness'])
         weighted += (int(ff)) * (data['metadata']['cost_components']['total_tardiness'])
      else:
         pre2["total_tardiness"] = 0
      if 'total_waiting_time' in data['metadata']['cost_components']:
         pre["total_waiting_time"] = (int(aoo))
         pre2["total_waiting_time"] = (int(aoo)) * (data['metadata']['cost_components']['total_waiting_time'])
         weighted += (int(aoo)) * (data['metadata']['cost_components']['total_waiting_time'])
      else:
         pre2["total_waiting_time"] = 0
      if 'total_extra_time' in data['metadata']['cost_components']:
         pre["total_extra_time"] = (int(gg))
         pre2["total_extra_time"] = (int(gg)) * (data['metadata']['cost_components']['total_extra_time'])
         weighted += (int(gg)) * (data['metadata']['cost_components']['total_extra_time'])
      else:
         pre2["total_extra_time"] = 0
      if 'max_idle_time' in data['metadata']['cost_components']:
         pre["max_idle_time"] = (int(solver.Value(Hmax)))
         pre2["max_idle_time"] = (int(solver.Value(Hmax))) * (data['metadata']['cost_components']['max_idle_time'])
         weighted += (int(solver.Value(Hmax))) * (data['metadata']['cost_components']['max_idle_time'])
      else:
         pre2["max_idle_time"] = 0
      if 'caregiver_preferences' in data['metadata']['cost_components']:
         pre["caregiver_preferences"] = (int(hh))
         pre2["caregiver_preferences"] = (int(hh)) * (data['metadata']['cost_components']['caregiver_preferences'])
         weighted += (int(hh)) * (data['metadata']['cost_components']['caregiver_preferences'])
      else:
         pre2["caregiver_preferences"] = 0
      if 'optional_patients' in data['metadata']['cost_components']:
         pre["optional_patients"] = (int(dd))
         pre2["optional_patients"] = (int(dd)) * (data['metadata']['cost_components']['optional_patients'])
         weighted += (int(dd)) * (data['metadata']['cost_components']['optional_patients'])
      else:
         pre2["optional_patients"] = 0
      if 'missed_lunch_break' in data['metadata']['cost_components']:
         pre["missed_lunch_break"] = (int(cc))
         pre2["missed_lunch_break"] = (int(cc)) * (data['metadata']['cost_components']['missed_lunch_break'])
         weighted += (int(cc)) * (data['metadata']['cost_components']['missed_lunch_break'])
      else:
         pre2["missed_lunch_break"] = 0
      print(pre)
      # !!!    if weighted!=solver.ObjectiveValue():
      #        print(weighted,solver.ObjectiveValue());input('')
      at = [-1 for w in range(m_numNodes)]
      solution = {}
      giri = list()
      s = list()
      ca = list()
      va = list()
      for i in range(m_numVehicles):
         giro = {}
         stringa = "c" + str(i + 1)
         giro["caregiver_id"] = stringa
         posti = list()
         old = 0
         cont = 1

         while cont == 1:
            for j in range(m_numNodes):
               if cont and solver.Value(x[old][j][i]) > 0.5:
                  if j >= ndepot and old >= ndepot and j < m_numNodes - ndepot and old < m_numNodes - ndepot:
                     if cd[old] < 0 and cd[old] != -1414:
                        uno = -cd[old] - ndepot
                     else:
                        uno = old - ndepot
                     if cd[j] < 0 and cd[j] != -1414:
                        due = -cd[j] - ndepot
                     else:
                        due = j - ndepot
                  if j == 0:
                     cont = 0
                  else:
                     posto = {}
                     if cd[j] < 0 and cd[j] != -1414:
                        jj = -cd[j]
                     else:
                        jj = j
                     start = int(float(solver.Value(t[j])))
                     if j == 0:
                        i = i  # arr=start-int(float(solver.Value(lw[i])))
                     else:
                        arr = start
                     posto["arrival_time"] = start
                     if float(solver.Value(t[j])) > at[jj]: at[jj] = float(solver.Value(t[j]))
                     posto["departure_time"] = solver.Value(t[j]) + p[j][i][r[j]]
                     # if posto["end_service_time"]- posto["start_service_time"]>p[j][i][r[j]]+0.001: #print("Problema",jj,i,posto["end_service_time"], #posto["start_service_time"],p[j][i][r[j]]);input('')
                     if jj >= m_numNodes - breakers:
                        for kk in range(m_numNodes):
                           if solver.Value(x[j][kk][i]) > 0.5:
                              if cd[kk] < 0 and cd[kk] != -1414:
                                 ck = -cd[kk] - ndepot
                              else:
                                 ck = kk - ndepot
                              if ck < 0:
                                 posto["patient"] = "depot"
                              else:
                                 posto["patient"] = "p" + str(ck)
                              break
                        posto["service"] = "lunch_break"
                     else:
                        posto["patient"] = "p" + str(jj - ndepot)
                        posto["service"] = "s" + str(r[j])
                        if jj == j:
                           ca.append("p" + str(jj - ndepot));
                           va.append(posto["arrival_time"])
                        visited[jj - ndepot] = 1
                     posti.append(posto)
                     old = j
         if len(posti) > 0: giro["locations"] = posti; giri.append(giro)
      solution["cost_components"] = pre2
      pa = [val for _, val in sorted(zip(va, ca))]
      solution["global_ordering"] = pa
      solution["routes"] = giri
      name = argv[0] + argv[1] + ".sol.json"
      print(solver.Value(Hmax))
      with open(name, "w") as outfile:
         sol = json.dumps(solution, indent=2)
         # print(sol)
         outfile.write(sol)
   if len(argv) > 2:
      s = "Hint " + argv[0] + " " + argv[1] + " " + str(solver.BestObjectiveBound()) + " " + str(
         solver.ObjectiveValue()) + " " + str(solver.NumBranches()) + " " + str(best_time) + " " + str(
         solver.WallTime()) + " " + str(solver.StatusName(status)) + " " + str(pre2) + "\n"
   else:
      s = "HHHC2 " + argv[0] + " " + argv[1] + " " + str(solver.BestObjectiveBound()) + " " + str(
         solver.ObjectiveValue()) + " " + str(solver.NumBranches()) + " " + str(best_time) + " " + str(
         solver.WallTime()) + " " + str(solver.StatusName(status)) + " " + str(pre2) + "\n"
   f1 = open("output.out", "a")
   f1.write(s)
   print(s)
   f1.close()

if __name__ == "__main__":
   if len(sys.argv) > 1:
      arg1 = sys.argv[1]
      arg2 = sys.argv[2] if len(sys.argv) > 2 else "3600"
   else:
      arg1, arg2 = "i-116.json", "3600"

   M = 250000
   main([arg1, arg2])
