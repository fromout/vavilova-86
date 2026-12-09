-- In print, keep a Markdown illustration with the italic caption below it.
-- Two consecutive illustrations form a comparison spread.
local function single(block, kind)
  return block and block.t == 'Para' and #block.content == 1 and block.content[1].t == kind
end

function Blocks(blocks)
  local out = pandoc.List()
  local i = 1
  while i <= #blocks do
    if single(blocks[i], 'Image') and single(blocks[i + 1], 'Emph') then
      local figures = pandoc.List()
      local qr = blocks[i].content[1].src:match("qr%-") ~= nil
      repeat
        figures:insert(pandoc.Div({blocks[i], blocks[i + 1]}, {class = 'figure'}))
        i = i + 2
      until #figures == (qr and 3 or 2) or not (single(blocks[i], 'Image') and single(blocks[i + 1], 'Emph')) or (qr and not blocks[i].content[1].src:match("qr%-"))
      if #figures == 1 then out:insert(figures[1])
      else out:insert(pandoc.Div(figures, {class = qr and 'comparison music-codes' or 'comparison'})) end
    else
      out:insert(blocks[i])
      i = i + 1
    end
  end
  return out
end
