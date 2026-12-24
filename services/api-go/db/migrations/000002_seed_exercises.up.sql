INSERT INTO exercises (slug, name, description, instructions, muscle_groups, analysis_supported) VALUES
('squat', 'Squat', 'Bài ngồi xuống đứng lên với trọng lượng cơ thể hoặc tạ.',
 ARRAY['Đứng hai chân rộng khoảng bằng vai.', 'Hạ hông xuống và ra sau, gối gập theo hướng mũi chân.', 'Đứng thẳng trở lại, giữ bàn chân chạm sàn.'],
 ARRAY['quadriceps', 'glutes', 'hamstrings'], true),
('push-up', 'Chống đẩy', 'Bài đẩy thân trên với trọng lượng cơ thể.',
 ARRAY['Chống hai tay rộng hơn vai một chút, thân người thẳng.', 'Gập khuỷu tay hạ ngực gần sàn.', 'Đẩy người lên tới khi tay duỗi thẳng.'],
 ARRAY['chest', 'triceps', 'shoulders'], false),
('bicep-curl', 'Cuốn tay trước', 'Bài gập khuỷu tay với tạ.',
 ARRAY['Đứng thẳng, cầm tạ, lòng bàn tay hướng ra trước.', 'Gập khuỷu tay nâng tạ lên, giữ khuỷu sát thân.', 'Hạ tạ xuống có kiểm soát.'],
 ARRAY['biceps'], false);
