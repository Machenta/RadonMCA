from validate import reference,base,csv
with open(base/'startup.csv','w') as stream:
 w=csv.writer(stream)
 w.writerow(['revision','stage','bank_fraction','within_2mV_ms','peak_V','max_tracking_error_V'])
 for n in (1,2):
  for fraction in (1,.5):
   w.writerow(['F6.7',n,fraction,*reference('F6.7',n,fraction,trans='startup')])
