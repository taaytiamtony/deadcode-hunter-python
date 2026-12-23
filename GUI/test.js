await ready
check(report.candidates.length===1 && $('snippet').textContent.includes('return 13'),'preview')
$('filter').value='missing';filterList();check($('show').disabled,'empty')
$('filter').value='forg';filterList();check($('symbol').textContent==='forgotten','search')
$('filter').value='';filterList()
await more();check($('snippet').textContent.includes('print(used())'),'surrounding lines')
check(!JSON.stringify(portable()).includes(report.root),'relative report')
$('type').value='class';filterList();check($('expand').disabled,'type filter')
$('type').value='';filterList()
return 'PASS · preview and search'
