// Optional Node.js regression check of our bundled JS with a minimal in-memory DOM.
// Only run on your own generated Solar_Demo.html.
const assert = require("node:assert/strict")
const fs = require("node:fs")
const vm = require("node:vm")
const html = fs.readFileSync("demo/Solar_Demo.html","utf8")
const elements = {}
function Option(text,value){this.text=text; this.value=value}
for (const [,tag,id] of html.matchAll(/<([a-z]+)[^>]*? id="([^"]+)"[^>]*>/g)) {
  elements[id]={tag,options:[],add(option){this.options.push(option)},classList:{toggle(){}},
                getBoundingClientRect(){return {left:0,width:720}}}
}
Object.assign(elements.g,{value:900})
Object.assign(elements.a,{value:25})
Object.assign(elements.w,{value:0})
const context = vm.createContext({document:{getElementById:id=>elements[id]},Option})
vm.runInContext(html.split("<script>")[1].split("</script>")[0],context)
const data=vm.runInContext("data",context)
const el=elements
assert.equal(el.day.options.length,87)
assert.equal(el.model.options.length,6)
assert.equal(el.stamp.textContent,"12:00")
assert.ok(el.daily.textContent.includes("14.36 W"))
assert.ok(el.readout.innerHTML.includes("259.7 W"))
assert.ok(el.readout.innerHTML.includes("265.1 W"))
function rows(filename){
  const [head,...rest]=fs.readFileSync(filename,'utf8').trim().split(/\r?\n/)
  const cols=head.split(',')
  return rest.map(line=>Object.fromEntries(line.split(',').map((x,i)=>[cols[i],x])))
}
const validation=rows("data/processed/validation.csv")
const metrics=rows("results/tables/validation.csv")
let points=0
for(const {value:date} of el.day.options){
  el.day.value=date;el.day.onchange()
  const ref = validation.filter(row=>row.source_time.startsWith(date))
  assert.equal(ref.length,data.days[date].length)
  for(const [j,{model,rmse_W}] of metrics.entries()){
    el.model.value=model;el.model.onchange()
    const rmse=Math.sqrt(ref.reduce((tot,row)=>tot+(+row[model+"_res_W"])**2,0)/ref.length)
    assert.ok(el.daily.textContent.includes(rmse.toFixed(2)+" W"))
    assert.equal(el.score.textContent,Number(rmse_W).toFixed(2)+" W")
    for (const [k,row] of ref.entries()){
      const values=data.days[date][k]
      assert.ok(Math.abs(+row.Pm-values[1])<1e-8)
      assert.ok(Math.abs(+row[model+"_W"]-values[j+6])<1e-8)
      points++
    }
  }
}
assert.equal(points,8391*6)
console.log("Passed",points,"predictions, 522 daily RMSE values and six aggregate scores against the Python CSVs.")
el.chart.onclick({clientX:0});assert.equal(+el.point.value,0)
el.point.value=2;el.point.oninput()
el.wind.onclick();assert.equal(el.historical.hidden,true)
assert.equal(el.power.textContent,"224.3 W")
el.breeze.onclick();assert.equal(el.power.textContent,"236.1 W")
assert.ok(el.effect.textContent.includes("12.5 °C cooler and 11.8 W"))
el.still.onclick();assert.equal(el.heat.textContent,"57.6 °C")
for (let [id,v] of [['g',910],['a',26],['w',0.1]]){
  el[id].value=v;el[id].oninput()
  assert.ok(el[id+"out"].textContent.startsWith(String(v)))
}
el.reset.onclick();assert.equal(el.power.textContent,"224.3 W")
el.hist.onclick();assert.equal(el.experiment.hidden,true)
console.log("Passed day/model selection, time selection, wind scenarios, sliders, tabs and reset in a Node.js DOM simulation.")
