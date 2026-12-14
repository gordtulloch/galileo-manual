-- Start each chapter (level-1 heading) on a new page in the merged .docx.
local first = true
function Header(h)
  if h.level == 1 then
    if first then first = false; return nil end
    return { pandoc.RawBlock('openxml', '<w:p><w:r><w:br w:type="page"/></w:r></w:p>'), h }
  end
end
